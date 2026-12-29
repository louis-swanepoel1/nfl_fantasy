"""A lineup slot's worth with an auto-sub behind its starter (scripts/model.slot_value):
chance he plays x his value if he plays + (1 - chance) x the sub's number. Every view that compares
or sums a starter's this-week number uses it: the lineup choice (model._plan_week), the change line
and close calls (suggestions), waiver lineup importance (bid_value.covered_lineup) and this week's
matchup odds (sim). Synthetic players only; the owner's names only label the shapes."""
import os
import sys
import unittest
import unittest.mock
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
sys.path.insert(0, os.path.dirname(__file__))

import bid_value as BV  # noqa: E402
import model  # noqa: E402
import sim  # noqa: E402
import suggestions as SG  # noqa: E402
import waivers  # noqa: E402
from sources import sast  # noqa: E402

SLOTS = ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"]
THU = datetime(2026, 12, 4, 1, 15, tzinfo=timezone.utc)
SUN = datetime(2026, 12, 6, 18, 0, tzinfo=timezone.utc)
LATE = SUN + timedelta(hours=3, minutes=5)
ON = {"max_subs": 2, "sub_start_time_eligibility": 0}
OFF = {"max_subs": 0}


def pl(pid, pos, healthy, p_play=1.0, ko=SUN, status=None, mean=None, **kw):
    return {"id": pid, "name": pid, "pos": pos, "exp_pts": round(healthy * p_play, 1), "healthy_pts": healthy,
            "mean_pts": mean if mean is not None else healthy, "p_play": p_play, "_ko": ko,
            "kickoff_utc": ko.strftime("%Y-%m-%dT%H:%M:%SZ"), "kickoff_sast": sast(ko), "weekday_et": "x",
            "game_id": pid, "bye": False, "on_ir": False, "injury": {"status": status}, "locked": False, **kw}


def owner_today(**over):
    """Smith in doubt (13.3 if he plays, 65%: 8.6) in a FLEX, Etienne (8.0) on the bench."""
    ps = {p["id"]: p for p in [
        pl("qb", "QB", 20), pl("rb1", "RB", 15), pl("wr1", "WR", 12.4), pl("wr2", "WR", 10.4),
        pl("te", "TE", 9.6), pl("McConkey", "WR", 9.8), pl("Smith", "WR", 13.3, 0.65, LATE, "Questionable"),
        pl("k", "K", 8), pl("def", "DEF", 9),
        pl("Etienne", "RB", 8.0), pl("bTE", "TE", 3.0)]}
    for k, v in over.items():
        ps[k].update(v)
    starters = ["qb", "rb1", "wr1", "wr2", "te", "McConkey", "Smith", "k", "def"]
    return list(ps.values()), starters


def plan(players, starters, settings=ON, now=None):
    return model._plan_week(players, SLOTS, starters, THU, settings, now=now)


def started(lineup):
    return sorted(pid for _, pid in lineup if pid)


class Formula(unittest.TestCase):
    def test_slot_value(self):
        q, b = pl("Smith", "WR", 13.3, 0.65, mean=14.5), pl("Etienne", "RB", 8.0, 0.9, mean=9.5)
        sv = model.slot_value(q, b)
        self.assertAlmostEqual(sv["pts"], 0.65 * 13.3 + 0.35 * b["exp_pts"], places=9)   # 8.645 + 0.35 x 7.2
        self.assertAlmostEqual(sv["mean"], 0.65 * 14.5 + 0.35 * 9.5 * 0.9, places=9)      # sums: the mean
        self.assertEqual(sv["sub_id"], "Etienne")

    def test_no_sub_is_his_own_number(self):
        q = pl("Smith", "WR", 13.3, 0.65)
        self.assertEqual(model.slot_value(q, None)["pts"], q["exp_pts"])

    def test_a_sure_starter_gains_nothing(self):
        q = pl("x", "WR", 10.0, 1.0)
        self.assertEqual(model.slot_value(q, pl("b", "RB", 8.0))["pts"], 10.0)

    def test_a_sub_whose_game_is_over_counts_his_points(self):
        b = pl("b", "RB", 8.0, locked=True, game_state="final", actual_pts=21.5)
        self.assertEqual(model.known_pts(b), 21.5)
        sv = model.slot_value(pl("q", "WR", 12.0, 0.5), b)
        self.assertAlmostEqual(sv["pts"], 0.5 * 12.0 + 0.5 * 21.5)

    def test_a_sub_under_way_counts_his_points_so_far_and_the_rest(self):
        ko = SUN
        now = ko + timedelta(minutes=92, seconds=30)    # half of sim.PROGRESS_HOURS (3 h 05) left
        b = pl("b", "RB", 8.0, ko=ko, locked=True, game_state="live", actual_pts=6.0)
        self.assertAlmostEqual(model.known_pts(b, now), 6.0 + 0.5 * 8.0)

    def test_no_points_yet_keeps_the_projection(self):
        self.assertEqual(model.known_pts(pl("b", "RB", 8.0, locked=True, game_state="live")), 8.0)


class Lineup(unittest.TestCase):
    def test_no_auto_subs_is_exactly_the_plain_lineup_and_plan(self):
        players, starters = owner_today()
        plain = model._fill(players, SLOTS, set(starters))
        want = model._plan_late(players, SLOTS, list(plain), starters, THU, OFF)
        self.assertEqual(plan(players, starters, OFF), want)

    def test_owner_today_the_lineup_does_not_change(self):
        players, starters = owner_today()
        swaps, lineup = plan(players, starters)
        self.assertEqual(started(lineup), sorted(starters))
        e = next(e for e in swaps if e["player_id"] == "Smith")
        self.assertEqual((e["kind"], e["sub"]["player_id"]), ("auto_sub", "Etienne"))

    def test_a_bench_player_in_doubt_starts_when_his_slot_beats_the_starter(self):
        # Bench WR in doubt: 16 if he plays, 55% (8.8 on his own) < McConkey 9.8; with Etienne (8.0)
        # behind him his slot is 0.55 x 16 + 0.45 x 8 = 12.4, so he starts over McConkey.
        players, starters = owner_today(Smith={"injury": {"status": None}, "p_play": 1.0, "exp_pts": 13.3})
        players.append(pl("Doubt", "WR", 16.0, 0.55, LATE, "Questionable"))
        swaps, lineup = plan(players, starters)
        self.assertIn("Doubt", started(lineup))
        self.assertNotIn("McConkey", started(lineup))
        e = next(e for e in swaps if e["player_id"] == "Doubt")
        self.assertEqual(e["kind"], "auto_sub")
        # Without auto-subs he stays on the bench (his own 8.8 is under McConkey's 9.8).
        _, plain = plan(players, starters, OFF)
        self.assertNotIn("Doubt", started(plain))

    def test_the_benched_starter_can_be_his_sub(self):
        # Doubt: 13 if he plays, 55% (7.2). With Etienne behind him: 10.75, barely over McConkey's
        # 10.4; but once he starts, the benched McConkey is the better sub: 0.55 x 13 + 0.45 x 10.4.
        players, starters = owner_today(Smith={"injury": {"status": None}, "p_play": 1.0, "exp_pts": 13.3},
                                        McConkey={"exp_pts": 10.4, "healthy_pts": 10.4})
        players.append(pl("Doubt", "WR", 13.0, 0.55, LATE, "Questionable"))
        swaps, lineup = plan(players, starters)
        self.assertIn("Doubt", started(lineup))
        e = next(e for e in swaps if e["player_id"] == "Doubt")
        self.assertIn(e["sub"]["player_id"], ("McConkey", "wr2"))

    def test_a_small_gain_keeps_the_lineup_as_it_is(self):
        # The league's game-time rule: his sub may not play before him, so only Etienne (late too)
        # can be his sub: 0.55 x 13 + 0.45 x 8 = 10.75 vs McConkey 10.4, under SLOT_SWITCH_MIN.
        players, starters = owner_today(Smith={"injury": {"status": None}, "p_play": 1.0, "exp_pts": 13.3},
                                        McConkey={"exp_pts": 10.4, "healthy_pts": 10.4},
                                        Etienne={"_ko": LATE})
        players.append(pl("Doubt", "WR", 13.0, 0.55, LATE, "Questionable"))
        v = 0.55 * 13.0 + 0.45 * 8.0
        self.assertLess(v - 10.4, model.SLOT_SWITCH_MIN)
        self.assertGreater(v, 10.4)
        _, lineup = plan(players, starters, {**ON, "sub_start_time_eligibility": 1})
        self.assertIn("McConkey", started(lineup))
        self.assertNotIn("Doubt", started(lineup))

    def test_nobody_in_doubt_is_one_plan_and_the_plain_lineup(self):
        """Auto-subs on, nobody in doubt: every slot is its own number, so no switch is even tried."""
        players, starters = owner_today(Smith={"injury": {"status": None}, "p_play": 1.0, "exp_pts": 13.3})
        calls = []
        real = model._plan_late

        def counted(*a, **k):
            calls.append(1)
            return real(*a, **k)
        model._plan_late = counted
        try:
            got = plan(players, starters)
        finally:
            model._plan_late = real
        self.assertEqual(len(calls), 1)
        plain = model._fill(players, SLOTS, set(starters))
        self.assertEqual(got, model._plan_late(players, SLOTS, list(plain), starters, THU, ON))

    def test_one_pass_only_without_auto_subs(self):
        """A league with no auto-subs never reaches the second pass, whoever is in doubt on the bench:
        one lineup fill and one plan, exactly as before this rule existed."""
        players, starters = owner_today(Smith={"injury": {"status": None}, "p_play": 1.0, "exp_pts": 13.3})
        players.append(pl("Doubt", "WR", 16.0, 0.55, LATE, "Questionable"))
        calls = {"plan": 0, "fill": 0}
        real_plan, real_fill = model._plan_late, model._fill

        def plan_(*a, **k):
            calls["plan"] += 1
            return real_plan(*a, **k)

        def fill_(*a, **k):
            calls["fill"] += 1
            self.assertFalse(k.get("value"))
            return real_fill(*a, **k)
        model._plan_late, model._fill = plan_, fill_
        try:
            plan(players, starters, OFF)
        finally:
            model._plan_late, model._fill = real_plan, real_fill
        self.assertEqual(calls["plan"], 1)

    def test_the_card_says_the_slot_inside_the_numbers_sentence(self):
        """The slot's worth is one clause of the card's second sentence (decision, then numbers; two
        sentences, model.SAY_MAX), the same number attach_slot_values puts on the entry and the player."""
        players, starters = owner_today()
        swaps, _ = plan(players, starters)
        e = next(e for e in swaps if e["player_id"] == "Smith")
        want = round(0.65 * 13.3 + 0.35 * 8.0, 1)
        text = "Auto-sub Etienne for Smith by Sun 20:00."    # the number is on the entry, not in the words (5 Dec 2026)
        self.assertEqual(e["text"], text)
        self.assertLessEqual(len(text), model.SAY_MAX)
        model.attach_slot_values(players, swaps)
        smith = next(p for p in players if p["id"] == "Smith")
        self.assertEqual((e["slot_pts"], smith["slot_value"]["pts"], smith["slot_value"]["sub_id"]),
                         (want, want, "Etienne"))
        self.assertEqual(e["text"], text)                  # the values are attached; the words were already whole
        others = [p for p in players if p["id"] != "Smith"]
        self.assertFalse(any("slot_value" in p for p in others))

    def test_every_card_variant_says_it_within_the_cap(self):
        """A plain auto-sub, a move to another slot, a sub in doubt himself and a TE-slot starter:
        each says the slot's worth inside the numbers sentence, in two sentences and SAY_MAX
        characters, and the number is the entry's slot_pts."""
        import re
        shapes = {
            "plain": owner_today(),
            # The WR (90%: 12.0) sits in a WR slot; only a back could cover him, so he trades places with a FLEX.
            "move": owner_today(Smith={"p_play": 0.9, "exp_pts": 12.0}, bTE={"on_ir": True}),
            "sub in doubt": owner_today(Etienne={"injury": {"status": "Questionable"}, "p_play": 0.7, "exp_pts": 5.6},
                                        bTE={"on_ir": True}),
            # Unlike the owner's roster: the starter in doubt is the tight end, covered by the bench TE.
            "TE slot": owner_today(Smith={"injury": {"status": None}, "p_play": 1.0, "exp_pts": 13.3},
                                   te={"injury": {"status": "Questionable"}, "p_play": 0.5, "exp_pts": 4.8}),
        }
        for name, (players, starters) in shapes.items():
            with self.subTest(name):
                swaps, _ = plan(players, starters)
                model.attach_slot_values(players, swaps)
                es = [e for e in swaps if e.get("kind") == "auto_sub"]
                self.assertEqual(len(es), 1, swaps)
                e = es[0]
                self.assertEqual(bool(e.get("from_slot")), name == "move")
                self.assertEqual(e["sub"]["in_doubt"], name == "sub in doubt")
                # No numbers in the words (owner, 5 Dec 2026: "Remove the numbers of the auto sub"); the
                # spot's worth stays on the entry for the lineup and the total.
                self.assertNotRegex(re.sub(r"\d{1,2}:\d\d|\b[a-z]+\d\b", "", e["text"]), r"\d", e["text"])  # the time; ids like wr2
                q = next(p for p in players if p["id"] == e["player_id"])
                self.assertIsInstance(e["slot_pts"], float)
                self.assertNotIn(f"{q['exp_pts']:.1f} alone", e["text"])     # his own number is on his row, once
                self.assertLessEqual(len(e["text"]), model.SAY_MAX, e["text"])
                self.assertLessEqual(len(re.findall(r"[.!?](?=\s|$)", e["text"])), 2, e["text"])
                self.assertNotIn("is worth about", e["text"])

    def test_long_names_give_up_the_slot_clause_before_anything_else(self):
        """The move shape with long names: the action and his odds stay, the slot's worth goes first."""
        players, starters = owner_today(Smith={"p_play": 0.9, "exp_pts": 12.0}, bTE={"on_ir": True})
        names = {"Smith": "Nick Westbrook-Ikhine", "Etienne": "Equanimeous St. Brown", "wr2": "Marquez Valdes-Scantling"}
        for p in players:
            p["name"] = names.get(p["id"], p["name"])
        swaps, _ = plan(players, starters)
        e = next(e for e in swaps if e["player_id"] == "Smith")
        self.assertEqual(e["from_slot"], "WR")
        self.assertLessEqual(len(e["text"]), model.SAY_MAX, e["text"])
        self.assertNotIn("slot worth", e["text"])
        for must in ("Move Westbrook-Ikhine to FLEX", "auto-sub St. Brown"):
            self.assertIn(must, e["text"])
        model.attach_slot_values(players, swaps)
        self.assertEqual(e["slot_pts"], round(0.9 * 13.3 + 0.1 * 8.0, 1))     # the number is still attached

    def test_who_else_could_be_his_sub(self):
        """slot_value["subs_ok"]: everyone else who could be his auto-sub from the bench, by the
        planner's own rule (fits his slot, expected to play, game to come, the league's game-time rule)."""
        players, starters = owner_today(bTE={"injury": {"status": "Out"}}, wr2={"locked": True})
        swaps, _ = plan(players, starters)
        model.attach_slot_values(players, swaps)
        sv = next(p for p in players if p["id"] == "Smith")["slot_value"]
        # Smith sits in a FLEX: RB, WR and TE fit; not the QB, K or DEF, his own sub, the one who is
        # out or the one whose game has kicked off.
        self.assertEqual(sv["subs_ok"], ["rb1", "wr1", "te", "McConkey"])
        # "Sub may not play before the starter": only games no earlier than Smith's late one.
        players, starters = owner_today(Etienne={"_ko": LATE}, wr1={"_ko": LATE})
        swaps, _ = plan(players, starters, {**ON, "sub_start_time_eligibility": 1})
        model.attach_slot_values(players, swaps)
        sv = next(p for p in players if p["id"] == "Smith")["slot_value"]
        self.assertEqual((sv["sub_id"], sv["subs_ok"]), ("Etienne", ["wr1"]))

    def test_a_played_sub_never_sets_the_slot(self):
        """His best sub has kicked off (owner, 26 Dec 2026: "Already played players aren't allowed to be
        selected as auto subs"): the slot is worth his chance with the next live sub, bTE, never the
        played player's points."""
        ko = SUN - timedelta(hours=1)
        players, starters = owner_today(Etienne={"locked": True, "_ko": ko, "kickoff_utc": ko.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                                 "actual_pts": 10.0, "game_state": "live"})
        swaps, _ = plan(players, starters, now=SUN)
        e = next(e for e in swaps if e["player_id"] == "Smith")
        self.assertNotIn("locked_in", e)
        self.assertEqual((e["kind"], e["sub"]["player_id"]), ("auto_sub", "bTE"))
        self.assertNotIn("Etienne", e["text"])
        self.assertLessEqual(len(e["text"]), model.SAY_MAX)
        model.attach_slot_values(players, swaps, SUN)
        self.assertEqual(e["slot_pts"], round(0.65 * 13.3 + 0.35 * 3.0, 1))

    def test_no_clause_when_the_slot_is_his_own_number(self):
        players, starters = owner_today(Smith={"p_play": 1.0, "exp_pts": 13.3})
        swaps, _ = plan(players, starters)
        model.attach_slot_values(players, swaps)
        e = next(e for e in swaps if e["player_id"] == "Smith")
        self.assertNotIn("slot worth", e["text"])
        self.assertTrue(e["text"].endswith("by Sun 20:00."), e["text"])


FLAT = ["QB", "RB", "WR", "TE"]          # a league with no FLEX
ONE_FLEX = ["QB", "RB", "WR", "FLEX"]
SUB_NOT_FIRST = {**ON, "sub_start_time_eligibility": 1}


def qb(pid, healthy, p_play=1.0, ko=SUN, status=None, **kw):
    return pl(pid, "QB", healthy, p_play, ko, status, matrix={"factors": []}, **kw)


def week(players, slots=SLOTS, settings=ON, **kw):
    """(plan, lineup, the lineup's worth, {starter: his auto-sub}) with Sleeper's starters = the plain lineup."""
    starters = [pid for _, pid in model._fill(players, slots, set()) if pid]
    swaps, lineup = model._plan_week(players, slots, starters, THU, settings, **kw)
    return swaps, lineup, model.lineup_worth(lineup, swaps, {p["id"]: p for p in players}), model.auto_sub_of(swaps)


def best_switch(players, slots, lineup, starters, settings):
    """Brute force: the best lineup one start/bench switch away, planned and valued by the planner's
    own rule 5 and total. (worth, in, out), or (None, None, None)."""
    by_id = {p["id"]: p for p in players}
    ids = [pid for _, pid in lineup if pid]
    best = (None, None, None)
    for x in [None] + list(players):         # None: the kept starters, planned again as they stand
        if x and (x["id"] in ids or not model._available(x)):
            continue
        for y in ids if x else [None]:
            keep = (set(ids) - {y}) | {x["id"]} if x else set(ids)
            lu = model._fill(players, slots, set(starters), exclude=set(by_id) - keep)
            if {pid for _, pid in lu if pid} != keep:
                continue
            sw, lu = model._plan_late(players, slots, lu, starters, THU, settings)
            w = model.lineup_worth(lu, sw, by_id)
            if best[0] is None or w > best[0]:
                best = (w, x and x["id"], y)
    return best


class Switches(unittest.TestCase):
    """Pass 2 of _plan_week: every bench player against every starter, whatever their positions,
    planned by rule 5 itself. Review, 2 Dec 2026: the old guess (a benched player in doubt with a
    third bench player behind him) missed the starter he displaces and never worked for a QB."""

    def no_bench(self):
        players, _ = owner_today(Smith={"injury": {"status": None}, "p_play": 1.0, "exp_pts": 13.3},
                                 McConkey={"exp_pts": 10.4, "healthy_pts": 10.4})
        return [p for p in players if p["id"] not in ("Etienne", "bTE")]

    def test_the_starter_he_displaces_is_his_sub_with_nobody_else_on_the_bench(self):
        # Doubt: 13.0 if he plays, 55%. McConkey 10.4. Doubt with McConkey behind him:
        # 0.55 x 13 + 0.45 x 10.4 = 11.83, +1.43. No third bench player exists.
        players = self.no_bench() + [pl("Doubt", "WR", 13.0, 0.55, LATE, "Questionable")]
        _, plain, w0, _ = week(players, settings=OFF)
        self.assertNotIn("Doubt", started(plain))
        _, lineup, w, subs = week(players)
        self.assertIn("Doubt", started(lineup))
        self.assertIn(subs["Doubt"], ("McConkey", "wr2"))       # both 10.4
        self.assertNotIn(subs["Doubt"], started(lineup))
        self.assertAlmostEqual(w - w0, 0.55 * 13.0 + 0.45 * 10.4 - 10.4, places=6)

    def test_a_weak_third_bench_player_changes_nothing(self):
        players = self.no_bench() + [pl("Doubt", "WR", 13.0, 0.55, LATE, "Questionable"), pl("bTE", "TE", 0.5)]
        _, lineup, _, subs = week(players)
        self.assertIn("Doubt", started(lineup))
        self.assertIn(subs["Doubt"], ("McConkey", "wr2"))

    def test_a_quarterback_in_doubt_starts_with_the_starter_behind_him(self):
        # Two QBs, nobody else on the bench: 26.0 at 70% with the 20.0 starter behind = 24.2.
        players = [qb("qb", 20), pl("rb", "RB", 15), pl("wr", "WR", 12), pl("te", "TE", 9),
                   qb("qb2", 26.0, 0.7, LATE, "Questionable")]
        _, plain, w0, _ = week(players, FLAT, OFF)
        self.assertIn("qb", started(plain))
        swaps, lineup, w, subs = week(players, FLAT)
        self.assertEqual(lineup[0], ("QB", "qb2"))
        self.assertEqual(subs, {"qb2": "qb"})
        self.assertAlmostEqual(w - w0, 0.7 * 26.0 + 0.3 * 20.0 - 20.0, places=6)
        e = next(e for e in swaps if e["player_id"] == "qb2")
        self.assertNotIn("24.2", e["text"])               # no numbers on an auto-sub card (owner, 5 Dec 2026)
        self.assertNotIn("slot", e["text"])
        self.assertLessEqual(len(e["text"]), model.SAY_MAX)

    def test_a_quarterback_switch_needs_the_margin_too(self):
        # 20.6 at 50% with the 20.0 starter behind: 20.3, +0.3: under SLOT_SWITCH_MIN, he stays.
        players = [qb("qb", 20), pl("rb", "RB", 15), pl("wr", "WR", 12), pl("te", "TE", 9),
                   qb("qb2", 20.6, 0.5, LATE, "Questionable")]
        self.assertEqual(week(players, FLAT)[1][0], ("QB", "qb"))
        players[-1] = qb("qb2", 22.0, 0.5, LATE, "Questionable")      # 21.0, +1.0
        self.assertEqual(week(players, FLAT)[1][0], ("QB", "qb2"))

    def test_a_tight_end_slot_with_no_flex_and_a_one_man_bench(self):
        # No FLEX: only the TE slot. 14.0 at 60% with the 9.0 starter behind = 12.0.
        players = [qb("qb", 20), pl("rb", "RB", 15), pl("wr", "WR", 12), pl("te", "TE", 9.0),
                   pl("te2", "TE", 14.0, 0.6, LATE, "Questionable")]
        _, lineup, _, subs = week(players, FLAT)
        self.assertEqual(lineup[3], ("TE", "te2"))
        self.assertEqual(subs, {"te2": "te"})

    def test_a_kicker_or_a_defense_is_no_exception(self):
        for pos in ("K", "DEF"):
            with self.subTest(pos=pos):
                players, _ = owner_today(Smith={"injury": {"status": None}, "p_play": 1.0, "exp_pts": 13.3})
                players.append(pl("two", pos, 12.0, 0.6, LATE, "Questionable"))    # 7.2 alone, under 8 or 9
                mine = pos.lower()
                own = next(p["exp_pts"] for p in players if p["id"] == mine)
                _, lineup, w, subs = week(players)
                self.assertIn("two", started(lineup))
                self.assertEqual(subs, {"two": mine})
                _, _, w0, _ = week(players, settings=OFF)
                self.assertAlmostEqual(w - w0, 0.6 * 12.0 + 0.4 * own - own, places=6)

    def test_a_sound_starter_is_benched_when_he_is_worth_more_as_the_sub(self):
        # Star (WR, 20.0 at 50%) kicks off late. The bench back plays early, and in this league a sub
        # may not play before his starter. The FLEX receiver plays late: benched for the back
        # (9.0 -> 7.5), he covers Star: 10 + 0.5 x 9.0 = 14.5. +3.0 on the lineup.
        players = [qb("qb", 20), pl("rb", "RB", 12), pl("Star", "WR", 20.0, 0.5, LATE, "Questionable"),
                   pl("wrB", "WR", 9.0, ko=LATE), pl("rbC", "RB", 7.5)]
        _, lineup, w, subs = week(players, ONE_FLEX, SUB_NOT_FIRST)
        self.assertEqual(started(lineup), sorted(["qb", "rb", "Star", "rbC"]))
        self.assertEqual(subs, {"Star": "wrB"})
        self.assertAlmostEqual(w, 20 + 12 + (10.0 + 0.5 * 9.0) + 7.5, places=6)
        # Where a sub may play first, the back covers him from the bench and nobody moves.
        _, lineup, _, subs = week(players, ONE_FLEX)
        self.assertIn("wrB", started(lineup))
        self.assertEqual(subs, {"Star": "rbC"})

    def test_a_backup_the_manual_plan_benched_becomes_the_auto_sub(self):
        # The same shape with the back at 8.6: rule 5's manual plan benches the receiver by itself
        # (a late swap that costs 0.4). On that bench he may be Star's auto-sub, so the lineup is
        # planned once more as it stands: an auto-sub, not a swap to make by hand at kickoff.
        players = [qb("qb", 20), pl("rb", "RB", 12), pl("Star", "WR", 20.0, 0.5, LATE, "Questionable"),
                   pl("wrB", "WR", 9.0, ko=LATE), pl("rbC", "RB", 8.6)]
        swaps, lineup, w, subs = week(players, ONE_FLEX, SUB_NOT_FIRST)
        self.assertEqual(started(lineup), sorted(["qb", "rb", "Star", "rbC"]))
        self.assertEqual(subs, {"Star": "wrB"})
        self.assertEqual([e["kind"] for e in swaps if e["player_id"] == "Star"], ["auto_sub"])
        self.assertAlmostEqual(w, 20 + 12 + (10.0 + 0.5 * 9.0) + 8.6, places=6)

    def test_his_displaced_starter_cannot_cover_him_if_he_would_play_first(self):
        players = [qb("qb", 20), pl("rb", "RB", 15), pl("wr", "WR", 12), pl("te", "TE", 9),
                   qb("qb2", 26.0, 0.7, LATE, "Questionable")]
        self.assertEqual(week(players, FLAT, SUB_NOT_FIRST)[1][0], ("QB", "qb"))      # 18.2 alone < 20

    def test_a_quarterback_our_model_cannot_value_is_left_to_keep_qbs(self):
        """Sleeper's starter without a value keeps his slot (model._keep_qbs); slot values never bench him."""
        players = [pl("qb", "QB", 20), pl("rb", "RB", 15), pl("wr", "WR", 12), pl("te", "TE", 9),
                   qb("qb2", 26.0, 0.7, LATE, "Questionable")]
        swaps, lineup = model._plan_week(players, FLAT, ["qb", "rb", "wr", "te"], THU, ON)
        self.assertEqual(lineup[0], ("QB", "qb"))

    def test_a_locked_player_never_changes_sides(self):
        mk = [qb("qb", 20), pl("rb", "RB", 15), pl("wr", "WR", 12), pl("te", "TE", 9)]
        # On the bench, kicked off: he can't be started any more.
        players = mk + [qb("qb2", 26.0, 0.7, THU, "Questionable", locked=True)]
        self.assertEqual(week(players, FLAT)[1][0], ("QB", "qb"))
        # In the lineup, kicked off (fixed in his slot, as build_board passes him): he can't be benched.
        players = [qb("qb", 20, ko=THU, locked=True)] + mk[1:] + [qb("qb2", 26.0, 0.7, LATE, "Questionable")]
        self.assertEqual(week(players, FLAT, fixed={0: "qb"})[1][0], ("QB", "qb"))
        self.assertEqual(week(players, FLAT)[1][0], ("QB", "qb"))
        # A bench player the caller holds out (exclude) stays out.
        players = mk + [qb("qb2", 26.0, 0.7, LATE, "Questionable")]
        self.assertEqual(week(players, FLAT, exclude={"qb2"})[1][0], ("QB", "qb"))

    def test_the_best_switch_is_the_one_kept(self):
        # Two bench QBs in doubt: 24.2 and 23.85 with the starter behind. The better one starts; the
        # other is 0.35 behind him, so starting the lesser first would never be put right.
        players = [qb("qb", 20), pl("rb", "RB", 15), pl("wr", "WR", 12), pl("te", "TE", 9),
                   qb("qb3", 25.5, 0.7, LATE, "Questionable"), qb("qb2", 26.0, 0.7, LATE, "Questionable")]
        _, lineup, w, subs = week(players, FLAT)
        self.assertEqual((lineup[0], subs), (("QB", "qb2"), {"qb2": "qb"}))

    def test_two_bench_players_in_doubt_can_both_start(self):
        players = self.no_bench() + [pl("Doubt", "WR", 13.0, 0.55, LATE, "Questionable"),
                                     qb("qb2", 26.0, 0.7, LATE, "Questionable")]
        next(p for p in players if p["id"] == "qb")["matrix"] = {"factors": []}
        _, lineup, _, subs = week(players)
        self.assertLessEqual({"Doubt", "qb2"}, set(started(lineup)))
        self.assertEqual(subs["qb2"], "qb")

    def test_the_search_ends(self):
        """Each kept switch adds SLOT_SWITCH_MIN and there are at most as many rounds as slots."""
        players = self.no_bench() + [pl("Doubt", "WR", 13.0, 0.55, LATE, "Questionable"),
                                     pl("bRB", "RB", 9.0, 0.5, LATE, "Questionable")]
        calls = []
        real = model._plan_late

        def counted(*a, **k):
            calls.append(1)
            return real(*a, **k)
        model._plan_late = counted
        try:
            week(players)
        finally:
            model._plan_late = real
        bench, slots = 2, len(SLOTS)
        self.assertLessEqual(len(calls), 1 + slots * (1 + bench * slots))

    SHAPES = {"standard": dict(QB=1, RB=4, WR=5, TE=2, K=1, DEF=1), "two_qb": dict(QB=2, RB=4, WR=4, TE=2, K=1, DEF=1),
              "te_heavy": dict(QB=1, RB=3, WR=4, TE=4, K=1, DEF=1), "thin_bench": dict(QB=1, RB=2, WR=3, TE=2, K=1, DEF=1),
              "thin_two_qb": dict(QB=2, RB=2, WR=3, TE=1, K=1, DEF=1), "two_k_def": dict(QB=1, RB=3, WR=4, TE=2, K=2, DEF=2)}
    RANGE = {"QB": (13, 26), "RB": (4, 19), "WR": (4, 19), "TE": (3, 14), "K": (6, 10), "DEF": (4, 11)}
    KICKOFFS = [SUN, SUN, LATE, SUN + timedelta(hours=7), SUN + timedelta(hours=31)]

    def random_roster(self, r, shape):
        ps = []
        for pos, n in self.SHAPES[shape].items():
            for k in range(n):
                u, h = r.random(), round(r.uniform(*self.RANGE[pos]), 1)
                pp, st = ((round(r.uniform(0.3, 0.9), 2), "Questionable") if u < 0.28 else
                          (0.0, "Out") if u < 0.32 else (1.0, None))
                ps.append(pl(f"{pos}{k}", pos, h, pp, r.choice(self.KICKOFFS), st, matrix={"factors": []}))
        r.shuffle(ps)
        return ps

    def test_no_single_switch_is_left_on_random_rosters(self):
        """Against brute force (best_switch): on 48 random rosters of six shapes (two QBs, four TEs,
        a thin bench, two kickers and defenses) the kept lineup is never 0.5+ short of a lineup one
        switch away, and never under the plain lineup's plan. 1,500 of them: scratch run, 2 Dec 2026."""
        import random
        r = random.Random(20261202)
        reshaped = set()
        for n in range(48):
            shape = list(self.SHAPES)[n % len(self.SHAPES)]
            players = self.random_roster(r, shape)
            settings = {"max_subs": r.choice([1, 2, 2, 3]), "sub_start_time_eligibility": r.choice([0, 0, 1])}
            starters = [pid for _, pid in model._fill(players, SLOTS, set()) if pid]
            by_id = {p["id"]: p for p in players}
            swaps, lineup = model._plan_week(players, SLOTS, starters, THU, settings)
            w = model.lineup_worth(lineup, swaps, by_id)
            plain = model._fill(players, SLOTS, set(starters))
            sw0, lu0 = model._plan_late(players, SLOTS, list(plain), starters, THU, settings)
            self.assertGreaterEqual(w, model.lineup_worth(lu0, sw0, by_id) - 1e-9, (n, shape))
            if started(lineup) != started(lu0):
                reshaped.add(shape)
            best, x, y = best_switch(players, SLOTS, lineup, starters, settings)
            if best is not None:
                self.assertLess(best - w, model.SLOT_SWITCH_MIN - 1e-9, (n, shape, x, y))
        self.assertLessEqual({"two_qb", "thin_bench", "two_k_def", "te_heavy"}, reshaped)   # the test bites


class Waivers(unittest.TestCase):
    """bid_value: a free agent must beat the starter's slot, not his bare number."""

    def roster(self):
        def entry(pid, pos, pts):
            return {"id": pid, "pos": pos, "weekly": {13: pts, 14: pts}}
        return [entry("qb", "QB", 20), entry("rb1", "RB", 15), entry("wr1", "WR", 12.4), entry("wr2", "WR", 10.4),
                entry("te", "TE", 9.6), entry("McConkey", "WR", 9.8), entry("Smith", "WR", 8.6),
                entry("k", "K", 8), entry("def", "DEF", 9), entry("Etienne", "RB", 8.0), entry("Strange", "TE", 0.0)]

    COVERS = {"Smith": {"sub": "Etienne", "pts": 11.4}}

    def impact(self, covers, drop="Strange"):
        cand = {"id": "Allgeier", "pos": "RB", "weekly": {13: 9.3, 14: 9.3}}
        return BV.lineup_impact(self.roster(), cand, drop, SLOTS, 13, weeks=[13], sims=0, covers=covers)["weeks"][0]

    def test_without_the_auto_sub_he_starts_over_the_starter(self):
        w = self.impact(None)
        self.assertTrue(w["starts"])
        self.assertEqual(w["replaces"], ["Smith"])
        self.assertAlmostEqual(w["gain"], 0.7, places=6)

    def test_with_it_he_does_not(self):
        w = self.impact(self.COVERS)
        self.assertFalse(w["starts"])
        self.assertEqual(w["replaces"], [])
        self.assertAlmostEqual(w["gain"], 0.0, places=6)

    def test_dropping_the_sub_loses_the_cover(self):
        w = self.impact(self.COVERS, drop="Etienne")
        self.assertTrue(w["starts"])
        self.assertEqual(w["replaces"], ["Smith"])

    def test_a_sub_who_starts_covers_nobody(self):
        players = [{"id": "a", "pos": "RB"}, {"id": "b", "pos": "RB"}]
        t, a = BV.covered_lineup(players, ["RB", "FLEX"], {"a": 5.0, "b": 6.0}, {"a": {"sub": "b", "pts": 9.0}})
        self.assertEqual(t, 11.0)            # both start: a at his own 5, not his slot's 9
        self.assertEqual(sorted(a.values()), ["a", "b"])

    def test_no_covers_is_best_lineup_exactly(self):
        players = [{"id": x, "pos": "WR"} for x in "abc"]
        pts = {"a": 3.0, "b": 7.0, "c": 5.0}
        self.assertEqual(BV.covered_lineup(players, ["WR", "FLEX"], pts, None), BV.best_lineup(players, ["WR", "FLEX"], pts))
        self.assertEqual(BV.covered_lineup(players, ["WR", "FLEX"], pts, {}), BV.best_lineup(players, ["WR", "FLEX"], pts))

    def test_later_weeks_ignore_it(self):
        cand = {"id": "Allgeier", "pos": "RB", "weekly": {13: 9.3, 14: 9.3}}
        a = BV.lineup_impact(self.roster(), cand, "Strange", SLOTS, 13, weeks=[13, 14], sims=0, covers=self.COVERS)
        b = BV.lineup_impact(self.roster(), cand, "Strange", SLOTS, 13, weeks=[13, 14], sims=0, covers=None)
        self.assertEqual(a["weeks"][1], b["weeks"][1])


class Odds(unittest.TestCase):
    PARAMS = sim.load_params()

    def row(self, pid, pos, proj, pp, team):
        return {"id": pid, "pos": pos, "team": team, "opp": None, "proj": proj, "p_play": pp}

    def test_the_sub_plays_when_his_starter_sits(self):
        if not self.PARAMS.get("marginals"):
            self.skipTest("no fitted sim parameters")
        q = self.row("q", "WR", 13.4, 0.5, "AAA")
        b = self.row("b", "RB", 9.6, 1.0, "BBB")
        theirs = [self.row("o", "WR", 10.0, 1.0, "CCC")]
        base = sim.simulate_matchup([dict(q)], theirs, n=20000, params=self.PARAMS)
        cov = sim.simulate_matchup([{**q, "sub": b}], theirs, n=20000, params=self.PARAMS)
        mq = sim.player_range("WR", 13.4, 1.0, self.PARAMS)["mean"]
        mb = sim.player_range("RB", 9.6, 1.0, self.PARAMS)["mean"]
        self.assertAlmostEqual(cov["my_mean"], 0.5 * mq + 0.5 * mb, delta=0.25)
        self.assertGreater(cov["win_prob"], 0.0)
        self.assertNotEqual(cov["my_mean"], base["my_mean"])

    def test_a_sure_starter_never_brings_his_sub_in(self):
        if not self.PARAMS.get("marginals"):
            self.skipTest("no fitted sim parameters")
        q = self.row("q", "WR", 13.4, 1.0, "AAA")
        b = self.row("b", "RB", 30.0, 1.0, "BBB")
        theirs = [self.row("o", "WR", 10.0, 1.0, "CCC")]
        cov = sim.simulate_matchup([{**q, "sub": b}], theirs, n=5000, params=self.PARAMS)
        mq = sim.player_range("WR", 13.4, 1.0, self.PARAMS)["mean"]
        self.assertLess(cov["my_mean"], mq + 0.5)

    def test_the_board_matchup_counts_the_sub(self):
        if not self.PARAMS.get("marginals"):
            self.skipTest("no fitted sim parameters")
        import test_sim as TS

        def run(with_sub):
            b = TS.Board().board()
            b["players"].append({"id": "10", "pos": "RB", "team": "NYG", "opp": "DAL", "bye": False, "exp_pts": 9.0,
                                 "healthy_pts": 9.0, "p_play": 1.0, "injury": {"status": None}})
            P = {p["id"]: p for p in b["players"]}
            P["2"]["p_play"] = 0.5                     # the WR in doubt
            if with_sub:
                P["2"]["slot_value"] = {"pts": 10.5, "sub_id": "10", "sub_name": "Ten"}
            m = [{"roster_id": 1, "matchup_id": 3, "starters": []},
                 {"roster_id": 2, "matchup_id": 3, "starters": ["100"]}]
            out = sim.matchup_block(b, m, {"100": {"healthy": 19.0, "p_play": 1.0}},
                                    {"100": {"position": "QB", "team": "PHI"}}, params=self.PARAMS, n=20000)
            return out, P
        plain, _ = run(False)
        cov, P = run(True)
        # Without the sub, the would-be zeros count as he plays except the share that reaches lineups
        # (lineup_dnp_factor: a manager swaps the rest by hand, priced as the starter himself). With
        # it, every one of them is the sub's points.
        f = self.PARAMS.get("lineup_dnp_factor", 1.0)
        ms = sim.player_range("WR", 12.0, 1.0, self.PARAMS)["mean"]
        mb = sim.player_range("RB", 9.0, 1.0, self.PARAMS)["mean"]
        want = (0.5 * ms + 0.5 * mb) - (1 - 0.5 * f) * ms
        self.assertAlmostEqual(cov["my_mean"] - plain["my_mean"], want, delta=0.4)
        self.assertGreater(P["2"]["slot_value"]["range"]["p10"], 0.0)
        # The sub draws from a stream of his own: the other team's simulated points are the very same
        # draws with or without him (their numbers on the page don't move when I set an auto-sub).
        for k in ("their_mean", "their_p10", "their_p50", "their_p90"):
            self.assertEqual(cov[k], plain[k], k)
        self.assertNotEqual(cov["my_mean"], plain["my_mean"])

    def test_a_starter_who_has_kicked_off_brings_no_sub(self):
        """Once his game is under way his points are known: the odds count them, never his sub."""
        if not self.PARAMS.get("marginals"):
            self.skipTest("no fitted sim parameters")
        import test_sim as TS

        def run(with_sub):
            b = TS.Board().board()
            b["players"].append({"id": "10", "pos": "RB", "team": "NYG", "opp": "DAL", "bye": False, "exp_pts": 9.0,
                                 "healthy_pts": 9.0, "p_play": 1.0, "injury": {"status": None}})
            P = {p["id"]: p for p in b["players"]}
            P["2"].update(p_play=0.5, game_state="final", actual_pts=3.0, locked=True)
            if with_sub:
                P["2"]["slot_value"] = {"pts": 10.5, "sub_id": "10", "sub_name": "Ten"}
            m = [{"roster_id": 1, "matchup_id": 3, "starters": []},
                 {"roster_id": 2, "matchup_id": 3, "starters": ["100"]}]
            out = sim.matchup_block(b, m, {"100": {"healthy": 19.0, "p_play": 1.0}},
                                    {"100": {"position": "QB", "team": "PHI"}}, params=self.PARAMS, n=5000)
            return out, P
        plain, _ = run(False)
        cov, P = run(True)
        self.assertEqual(cov["my_mean"], plain["my_mean"])
        self.assertNotIn("range", P["2"]["slot_value"])

    def test_slot_range_has_a_floor(self):
        if not self.PARAMS.get("marginals"):
            self.skipTest("no fitted sim parameters")
        q = self.row("q", "WR", 13.4, 0.5, "AAA")
        alone = sim.player_range("WR", 13.4, 0.5, self.PARAMS)
        r = sim.slot_range(q, self.row("b", "RB", 9.6, 1.0, "BBB"), self.PARAMS)
        self.assertEqual(alone["p10"], 0.0)
        self.assertGreater(r["p10"], 0.0)
        self.assertGreater(r["mean"], alone["mean"])


class Suggestions(unittest.TestCase):
    def test_a_bench_player_must_beat_the_slot_not_the_bare_number(self):
        import test_suggestions as TS
        b = TS.board()
        calls = SG.week_close_calls(b)
        self.assertEqual(len(calls), 1)
        starter = calls[0]["players"][0]
        P = {p["id"]: p for p in b["players"]}
        P[starter]["slot_value"] = {"pts": 11.0, "sub_id": "zz", "sub_name": "Someone Else"}
        self.assertEqual(SG.week_close_calls(b), [])

    def test_another_starter_s_sub_counts_net_of_the_cover_he_would_take(self):
        import test_suggestions as TS
        b = TS.board()
        calls = SG.week_close_calls(b)
        starter, bench = calls[0]["players"]
        P = {p["id"]: p for p in b["players"]}
        other = next(l["player_id"] for l in b["lineup"] if l["player_id"] not in (starter, bench)
                     and P[l["player_id"]]["pos"] in ("WR", "RB") and P[l["player_id"]]["exp_pts"] > P[starter]["exp_pts"])
        # He covers another starter whose slot gains 0.4 from him: still close (9.2 vs 9.7 x 0.9).
        P[other]["slot_value"] = {"pts": P[other]["exp_pts"] + 0.4, "sub_id": bench, "sub_name": "x"}
        calls = SG.week_close_calls(b)
        self.assertEqual(len(calls), 1)
        e = P[bench]["exp_pts"]
        self.assertIn(f"{e:.1f} projected, {e - 0.4:.1f} after the auto-sub cover he'd take away", calls[0]["why"])
        # A 2-point cover: starting him would cost more than he adds over the weakest starter.
        P[other]["slot_value"]["pts"] = P[other]["exp_pts"] + 2.0
        self.assertEqual(SG.week_close_calls(b), [])

    def cover_board(self, subs_ok):
        """Etienne (9.6, bench) is Smith's auto-sub: Smith's slot gains 2.0 from him. The weakest
        starter Etienne could replace is McConkey (9.7)."""
        import test_suggestions as TS
        b = TS.board()
        P = {p["id"]: p for p in b["players"]}
        P["fx1"]["slot_value"] = {"pts": P["fx1"]["exp_pts"] + 2.0, "sub_id": "bn1", "sub_name": "Travis Etienne Jr.",
                                  "subs_ok": subs_ok}
        return b, P

    def test_nobody_else_could_cover_the_whole_cover_goes(self):
        b, _ = self.cover_board([])
        self.assertEqual(SG.week_close_calls(b), [])               # 9.6 - 2.0 = 7.6 < 0.9 x 9.7

    def test_the_benched_starter_takes_over_the_cover(self):
        """McConkey (9.7) could be Smith's auto-sub once he is benched, and he is at least as good a
        sub as Etienne: starting Etienne costs Smith's slot nothing, so the close call stands on the
        plain numbers."""
        b, P = self.cover_board(["fx2"])
        calls = SG.week_close_calls(b)
        self.assertEqual([c["players"] for c in calls], [["fx2", "bn1"]])
        self.assertIn("Etienne 9.6 projected (-1%)", calls[0]["why"])
        self.assertNotIn("cover", calls[0]["why"])
        # A weaker stand-in keeps only his share of the cover: 2.0 x (1 - 4.8 / 9.6) = 1.0 lost.
        P["fx2"]["exp_pts"] = 4.8
        P["wr2"]["exp_pts"] = 9.0                                   # now the weakest he could replace
        b["players"] = list(P.values())
        self.assertEqual(SG.cover_lost(P["bn1"], P["fx2"], [(l["slot"], P[l["player_id"]]) for l in b["lineup"]],
                                       P, {l["player_id"] for l in b["lineup"]}), 1.0)

    def test_a_free_bench_player_takes_over_part_of_the_cover(self):
        """Warren (7.0, bench, nobody's sub) could be Smith's sub instead: the slot loses only
        2.0 x (1 - 7.0 / 9.6) = 0.54, so Etienne counts 9.06 against McConkey's 9.7: still close."""
        b, P = self.cover_board(["bn2"])
        calls = SG.week_close_calls(b)
        self.assertEqual(len(calls), 1)
        self.assertIn("Etienne 9.6 projected, 9.1 after the auto-sub cover he'd take away (-7%)", calls[0]["why"])
        # Warren is another starter's sub already: he can't take Smith's cover too.
        P["wr1"]["slot_value"] = {"pts": P["wr1"]["exp_pts"], "sub_id": "bn2", "sub_name": "Tyler Warren"}
        self.assertEqual(SG.week_close_calls(b), [])

    def test_the_weakest_starter_is_picked_by_his_slot(self):
        """McConkey is the weakest by his bare number (9.7), but his slot is worth 20 with a sub behind
        him; the weakest slot Etienne could take is Smith's (10.2), and that is the close call."""
        import test_suggestions as TS
        b = TS.board()
        P = {p["id"]: p for p in b["players"]}
        P["fx1"]["exp_pts"] = P["fx1"]["healthy_pts"] = 10.2
        P["fx2"]["slot_value"] = {"pts": 20.0, "sub_id": "bn2", "sub_name": "Tyler Warren"}
        calls = SG.week_close_calls(b)
        self.assertEqual([c["players"] for c in calls], [["fx1", "bn1"]])

    def test_the_change_line_s_close_rule_uses_the_slot(self):
        """Sleeper has Etienne (9.6) in Smith's FLEX; the board starts Smith, 10.0 on his own (close)
        but 14.0 with his auto-sub (not close): no "Close:" in the line."""
        import test_suggestions as TS
        b = TS.board()
        P = {p["id"]: p for p in b["players"]}
        P["fx1"].update(slot="BN", exp_pts=10.0, healthy_pts=10.0)
        P["bn1"]["slot"] = "FLEX"
        why = SG.week_lineup(b)[0]["why"]
        self.assertIn("Smith over Etienne is close", why)          # on bare numbers it is close
        P["fx1"]["slot_value"] = {"pts": 14.0, "sub_id": "bn2", "sub_name": "Tyler Warren"}
        why = SG.week_lineup(b)[0]["why"]
        self.assertNotIn("close", why)

    def test_the_change_line_never_calls_his_own_sub_close(self):
        """Sleeper has Etienne (9.6) in Smith's FLEX; the board starts Smith (10.0, 10.4 with his
        auto-sub). Etienne is within 10% of that, but he is the auto-sub himself: the Auto-subs
        card already pairs them, so no "Close: Smith over Etienne, check news"."""
        import test_suggestions as TS
        b = TS.board()
        P = {p["id"]: p for p in b["players"]}
        P["fx1"].update(slot="BN", exp_pts=10.0, healthy_pts=10.0)
        P["bn1"]["slot"] = "FLEX"
        P["fx1"]["slot_value"] = {"pts": 10.4, "sub_id": "bn2", "sub_name": "Tyler Warren"}
        b["late_swap"] = [{"kind": "auto_sub", "player_id": "fx1", "name": "DeVonta Smith",
                           "sub": {"player_id": "bn2", "name": "Tyler Warren"}, "text": "x"}]
        self.assertIn("Smith over Etienne is close", SG.week_lineup(b)[0]["why"])     # Warren is the sub: still close
        P["fx1"]["slot_value"].update(sub_id="bn1", sub_name="Travis Etienne Jr.")
        b["late_swap"][0]["sub"] = {"player_id": "bn1", "name": "Travis Etienne Jr."}
        why = SG.week_lineup(b)[0]["why"]
        self.assertNotIn("close", why)
        self.assertIn("Smith 10.4 with Etienne as his auto-sub", why)

    def test_the_change_line_lists_the_starters_by_their_slot(self):
        """Two starters in: Smith 10.0 on his own but 14.0 with his auto-sub goes before Odunze 12.3."""
        import test_suggestions as TS
        b = TS.board()
        P = {p["id"]: p for p in b["players"]}
        P["fx1"].update(slot="BN", exp_pts=10.0, healthy_pts=10.0)
        P["wr2"]["slot"] = "BN"
        P["bn1"]["slot"], P["bn2"]["slot"] = "FLEX", "WR"
        self.assertTrue(SG.week_lineup(b)[0]["text"].startswith("Start Odunze at WR and Smith at FLEX"))
        P["fx1"]["slot_value"] = {"pts": 14.0, "sub_id": "zz", "sub_name": "Someone Else"}
        self.assertTrue(SG.week_lineup(b)[0]["text"].startswith("Start Smith at FLEX and Odunze at WR"))

    def test_the_change_line_names_the_slot(self):
        import test_suggestions as TS
        b = TS.board()
        P = {p["id"]: p for p in b["players"]}
        P["fx1"]["slot"] = "BN"                      # Sleeper has him benched; the board starts him
        P["fx1"]["slot_value"] = {"pts": 14.0, "sub_id": "bn1", "sub_name": "Travis Etienne Jr."}
        P["bn2"]["slot"] = "FLEX"
        why = SG.week_lineup(b)[0]["why"]
        self.assertIn("Smith 14.0 with Etienne as his auto-sub", why)


class StreamDrop(unittest.TestCase):
    """A starter's auto-sub is part of that starter's slot this week: a one-week K/DEF stream never
    drops him (waivers.build_plan / claim_plan), or the Waivers plan would undo the Auto-subs card."""

    market = {"uncontested": {"n": 20, "median": 1, "max": 10},
              "contested": {"n": 20, "median": 8, "p75": 11, "max": 18}}

    def out(self):
        cand = {"player_id": "WAS", "name": "Washington", "team": "WAS", "this_week": 9.1, "ros": 6.6,
                "playoff_avg": 7.0, "opp": "X", "availability": {"status": "waivers"}, "ros_from_week": 12,
                "my_ros": 6.4}
        dfn = {"mine": {"id": "KC", "name": "Chiefs", "this_week": 4.7, "ros": 6.4, "playoff_avg": 7.2},
               "stream": [cand], "pivot": [cand], "advice": [{"kind": "stream", "player_id": "WAS"}]}
        return {"faab_left": 48, "timing": {"next_run_sast": "Wed"}, "defense": dfn, "kicker": {},
                "_fa_pool": [{"player_id": "60", "pos": "WR", "ros": 9.0}]}

    def drops(self, sub):
        d = {"player_id": "77", "name": "Bernard", "pos": "WR", "ros": 5.0, "starter": False}
        return [{**d, "auto_sub_for": "Williams"} if sub else d]

    def test_no_sub_the_bench_player_is_the_stream_drop(self):
        p = waivers.build_plan(self.out(), self.drops(False), [], {"DEF": self.market})
        self.assertEqual([s["drop"]["name"] for s in p["steps"]], ["Bernard"])

    def test_a_sub_is_never_the_stream_drop(self):
        p = waivers.build_plan(self.out(), self.drops(True), [], {"DEF": self.market})
        self.assertEqual(p["steps"], [])
        blk = self.out()["defense"]
        cp = waivers.claim_plan(blk, "DEF", self.market, 48, self.drops(True), set(), blk["stream"], "Wed")
        self.assertEqual(cp["steps"], [])


class OnTheBoard(unittest.TestCase):
    """build_board on the fixture league: the waiver importance gets the slot of every starter with an
    auto-sub (and nothing without auto-subs), and the board's starter carries his slot."""

    @classmethod
    def setUpClass(cls):
        from unittest import mock
        import fixtures

        def build(settings):
            calls = []
            real = BV.importance

            def spy(*a, **kw):
                calls.append(kw.get("covers"))
                hooks.setdefault(bool(settings), []).append(kw.get("this_week"))
                return real(*a, **kw)
            inp = fixtures.inputs()
            inp.league["settings"] = {**inp.league["settings"], **settings}
            inp.sleeper_players["6"].update(injury_status="Questionable", injury_body_part="Hamstring")
            with mock.patch.object(BV, "importance", spy):
                return model.build_board(inp), calls
        hooks = cls.hooks = {}
        cls.on, cls.on_calls = build({"max_subs": 2})
        cls.off, cls.off_calls = build({})

    def test_waivers_get_no_covers(self):
        """Owner, 11 Dec 2026: a starter in doubt is no waiver need. The board still gives "6" his
        auto-sub (rule 5), but the waiver importance never reads it (was: test_waivers_get_the_covers)."""
        P = {p["id"]: p for p in self.on["players"]}
        self.assertTrue(P["6"]["slot_value"]["sub_id"])
        self.assertTrue(self.on_calls)
        self.assertTrue(all(c is None for c in self.on_calls + self.off_calls))

    def test_the_sub_is_marked_as_no_stream_drop(self):
        """waivers.build marks the auto-sub in its drop list (what build_plan reads)."""
        from unittest import mock
        import fixtures
        seen = {}
        real = waivers.build_plan

        def spy(out, drops, *a, **kw):
            seen["drops"] = drops
            return real(out, drops, *a, **kw)
        inp = fixtures.inputs()
        inp.league["settings"] = {**inp.league["settings"], "max_subs": 2}
        inp.sleeper_players["6"].update(injury_status="Questionable", injury_body_part="Hamstring")
        with mock.patch.object(waivers, "build_plan", spy):
            b = model.build_board(inp)
        sv = next(p for p in b["players"] if p["id"] == "6")["slot_value"]
        marked = {d["player_id"]: d.get("auto_sub_for") for d in seen["drops"] if d.get("auto_sub_for")}
        self.assertEqual(marked, {sv["sub_id"]: next(p["name"] for p in b["players"] if p["id"] == "6")})
        self.assertTrue(all(not d.get("auto_sub_for") for d in self.off["waivers"].get("drop_candidates", [])))

    def test_only_the_covered_starter_carries_a_slot(self):
        self.assertEqual([p["id"] for p in self.on["players"] if "slot_value" in p], ["6"])
        self.assertFalse(any("slot_value" in p for p in self.off["players"]))
        e = next(e for e in self.on["late_swap"] if e["kind"] == "auto_sub")
        self.assertEqual(e["slot_pts"], next(p for p in self.on["players"] if p["id"] == "6")["slot_value"]["pts"])

    def test_this_week_is_the_planner_only_with_auto_subs(self):
        """With auto-subs the waiver importance asks the board's planner about this week (rule 8);
        without them nothing is passed, so those boards are the plain best lineup as before."""
        self.assertTrue(self.hooks[True] and any(callable(h) for h in self.hooks[True]))
        self.assertTrue(self.hooks[False] and all(h is None for h in self.hooks[False]))


# ---------------------------------------------------------------------------
# Waiver cover (rule 8, owner 1 Dec 2026): a pickup who raises this week's lineup is a target, by
# beating a starter's slot or by being a better auto-sub than the one I have.
# ---------------------------------------------------------------------------
import copy  # noqa: E402
import itertools  # noqa: E402
import random  # noqa: E402

import lineup as LU  # noqa: E402


def brute_covered(players, slots, pts, covers):
    """Every lineup and every choice of who sits behind whom: the best total."""
    ids = [p["id"] for p in players if pts.get(p["id"], 0) > 0]
    pos = {p["id"]: p["pos"] for p in players}
    best = 0.0
    for pick in itertools.product([None] + ids, repeat=len(slots)):
        used = [x for x in pick if x]
        if len(set(used)) != len(used) or any(x and not LU.can_start(pos[x], sl) for x, sl in zip(pick, slots)):
            continue
        cov = [q for q in used if q in covers]
        opts = []
        for q in cov:
            c = covers[q]
            o = [(None, pts[q])]
            if c["sub"] in ids and c["sub"] not in used:
                o.append((c["sub"], c["pts"]))
            o += [(x, c["pts"] + (1 - c["p_play"]) * (pts[x] - c["sub_pts"])) for x in c.get("subs_ok", [])
                  if x in ids and x not in used and x != c["sub"]]
            opts.append(o)
        base = sum(pts[x] for x in used if x not in cov)
        for choice in itertools.product(*opts):
            subs = [b for b, _ in choice if b]
            if len(set(subs)) == len(subs):
                best = max(best, base + sum(v for _, v in choice))
    return best


class CoveredLineupAgainstBruteForce(unittest.TestCase):
    def test_the_reviewed_case_the_starter_keeps_his_cover_and_the_next_man_starts(self):
        P = [{"id": x, "pos": "WR"} for x in "qbw"]
        pts = {"q": 8.7, "b": 8.0, "w": 7.5}
        t, a = BV.covered_lineup(P, ["WR", "FLEX"], pts, {"q": {"sub": "b", "pts": 11.0}})
        self.assertAlmostEqual(t, 18.5)                 # not 16.7 (q and b both starting)
        self.assertEqual(sorted(a.values()), ["q", "w"])
        roster = [{"id": x, "pos": "WR", "weekly": {13: pts[x]}} for x in "qbw"]
        cand = {"id": "c", "pos": "WR", "weekly": {13: 9.0}}
        w = BV.lineup_impact(roster, cand, None, ["WR", "FLEX"], 13, weeks=[13], sims=0,
                             covers={"q": {"sub": "b", "pts": 11.0}})["weeks"][0]
        self.assertAlmostEqual(w["gain"], 1.5)          # over w, not "+3.3, replaces b"
        self.assertEqual(w["replaces"], ["w"])

    def test_random_rosters(self):
        rng = random.Random(7)
        shapes = (["WR", "FLEX"], ["RB", "WR", "FLEX"], ["QB", "TE", "FLEX"], ["QB", "RB", "WR", "TE"],
                  ["TE", "SUPER_FLEX"], ["WR", "WR", "FLEX"])
        covered = 0
        for n in range(600):
            slots = rng.choice(shapes)
            players = [{"id": f"p{i}", "pos": rng.choice(["QB", "RB", "WR", "WR", "TE"])}
                       for i in range(rng.randint(2, 6))]
            pts = {p["id"]: round(rng.uniform(0, 14), 1) for p in players}
            ids = [p["id"] for p in players]
            covers = {}
            for q in rng.sample(ids, min(len(ids), rng.randint(1, 2))):
                others = [x for x in ids if x != q]
                sub = rng.choice(others + ["gone"])      # "gone": his sub is not on this roster (dropped)
                pp = rng.choice([0.3, 0.5, 0.65, 0.9])
                sub_pts = pts.get(sub, 8.0)
                covers[q] = {"sub": sub, "p_play": pp, "sub_pts": sub_pts, "pts": pts[q] + (1 - pp) * sub_pts,
                             "subs_ok": rng.sample(others, rng.randint(0, len(others)))}
            got, a = BV.covered_lineup(players, slots, pts, covers)
            want = brute_covered(players, slots, pts, covers)
            self.assertAlmostEqual(got, want, places=6, msg=f"roster {n}: {slots} {players} {pts} {covers}")
            plain = BV.best_lineup(players, slots, pts)[0]
            self.assertGreaterEqual(got, plain - 1e-9)
            covered += got > plain + 1e-9
        self.assertGreater(covered, 100)                 # the covers decide a fair share of these


def fa(pid, pos, healthy, p_play=1.0, ko=SUN, status=None, name=None):
    """A free agent as waivers hands him to the planner (model.planner_player)."""
    return model.planner_player(pid, name or pid, pos, "FA", round(healthy * p_play, 1),
                                {"kickoff": ko, "weekday_et": "x", "game_id": pid, "opp": "OPP", "home": True},
                                injury={"status": status}, healthy_pts=healthy, mean_pts=healthy)


def moves_for(players, starters, settings=ON, **kw):
    return waivers.WeekMoves(model.week_planner(SLOTS, starters, THU, settings, **kw), players)


def imp_of(players, starters, cand, drop, market=None, **kw):
    """bid_value.importance for this week alone, this week valued by the planner."""
    mv = moves_for(players, starters, **kw)
    roster = [{"id": p["id"], "pos": p["pos"], "weekly": {13: p["exp_pts"]}} for p in players]
    entry = {"id": cand["id"], "pos": cand["pos"], "weekly": {13: cand["exp_pts"]}}
    return BV.importance(roster, entry, drop, SLOTS, 13, 250, market or {"likely": 0, "p25": 0, "p75": 0, "p90": 0},
                         weeks=[13], sims=0, names={p["id"]: p["name"] for p in players},
                         this_week=lambda c, d: mv.move(cand, d))


class WaiverCover(unittest.TestCase):
    """The owner's shape (Smith 65% in a FLEX with Etienne 8.0 behind him: slot 11.4) and shapes
    unlike it: a QB, a TE slot with a thin bench, a kicker, a locked starter."""

    def test_a_better_auto_sub_is_no_target(self):
        """Owner, 11 Dec 2026 (was: test_a_better_auto_sub_is_a_target_and_says_so): a pickup who would
        only sit behind Smith (65%) as a better auto-sub gains nothing this week: no class, bid or words."""
        players, starters = owner_today()
        imp = imp_of(players, starters, fa("Allgeier", "RB", 9.4), "bTE", market={"likely": 2, "p25": 1, "p75": 2, "p90": 3})
        self.assertEqual(imp["pts_over_lineup_week"], 0.0)
        self.assertNotIn("cover", imp)
        self.assertEqual(imp["start_weeks"], [])
        self.assertEqual(imp["class"], "bench")
        self.assertEqual(imp["suggested"], 0)
        self.assertNotIn("auto-sub", imp["why"])

    def test_he_does_not_start_over_a_slot_worth_more(self):
        players, starters = owner_today()
        mv = moves_for(players, starters).move(fa("Allgeier", "RB", 9.3), "bTE")
        self.assertFalse(mv["starts"])                           # 9.3 beats Smith's 8.6, not his slot's 11.4
        self.assertEqual((mv["gain"], "cover" in mv), (0.0, False))   # and sitting behind him counts nothing

    def test_beating_a_starter_counts_the_whole_lineup(self):
        players, starters = owner_today()
        mv = moves_for(players, starters).move(fa("Star", "WR", 12.0), "bTE")
        self.assertTrue(mv["starts"])
        self.assertEqual(mv["replaces"], ["McConkey"])
        # +2.2 over McConkey, who then sits behind Smith in Etienne's place: + 0.35 x (9.8 - 8.0).
        self.assertAlmostEqual(mv["gain"], (12.0 - 9.8) + 0.35 * (9.8 - 8.0), places=6)
        self.assertNotIn("cover", mv)

    def test_dropping_the_sub_passes_the_cover_to_the_next_best(self):
        players, starters = owner_today()
        m = moves_for(players, starters)
        weak = m.move(fa("Depth", "RB", 2.0), "Etienne")         # bTE (3.0) is the next best behind Smith
        self.assertAlmostEqual(weak["gain"], 0.35 * (3.0 - 8.0), places=6)
        self.assertAlmostEqual(weak["own_gain"], 0.0, places=6)
        self.assertNotIn("cover", weak)
        mid = m.move(fa("Mid", "RB", 5.0), "Etienne")            # he takes the cover himself, at a loss
        self.assertAlmostEqual(mid["gain"], 0.35 * (3.0 - 8.0), places=6)
        self.assertAlmostEqual(mid["own_gain"], 0.0, places=6)    # owner, 11 Dec: sitting behind Smith is no gain
        self.assertNotIn("cover", mid)                           # worse than Etienne: never "better auto-sub"
        good = m.move(fa("Good", "RB", 9.4), "Etienne")
        self.assertNotIn("cover", good)
        self.assertAlmostEqual(good["gain"], 0.35 * (3.0 - 8.0), places=6)   # only what the drop costs

    def test_a_qb_in_doubt_with_nobody_behind_him(self):
        """Owner, 11 Dec 2026: no cover row for my QB at 60% even with nobody behind him."""
        DOUBT_QB = {"p_play": 0.6, "exp_pts": 12.0, "injury": {"status": "Questionable"}, "matrix": {"value": 12.0}}
        players, starters = owner_today(qb=dict(DOUBT_QB))
        imp = imp_of(players, starters, fa("QB2", "QB", 15.0), "bTE")
        self.assertNotIn("cover", imp)
        self.assertEqual(imp["pts_over_lineup_week"], 0.0)
        rb = moves_for(*owner_today(qb=dict(DOUBT_QB))).move(fa("RB9", "RB", 7.0), "bTE")
        self.assertEqual((rb["gain"], rb["starts"], "cover" in rb), (0.0, False, False))

    def test_a_te_slot_and_a_thin_bench(self):
        ps = [pl("qb", "QB", 20), pl("rb1", "RB", 15), pl("wr1", "WR", 12), pl("wr2", "WR", 10),
              pl("te", "TE", 10.0, 0.5, LATE, "Questionable"), pl("f1", "RB", 9), pl("f2", "WR", 9),
              pl("k", "K", 8), pl("def", "DEF", 9)]
        starters = [p["id"] for p in ps]
        m = moves_for(ps, starters)
        te = m.move(fa("TE2", "TE", 6.0), None)                   # behind my TE in doubt: no gain (owner, 11 Dec)
        self.assertEqual((te["gain"], "cover" in te), (0.0, False))
        wr = m.move(fa("WR9", "WR", 8.0), None)
        self.assertEqual((wr["gain"], "cover" in wr), (0.0, False))
        # No tight end at all: he starts, and the row names the empty slot he fills.
        none = moves_for([p for p in ps if p["id"] != "te"], starters).move(fa("TE2", "TE", 6.0), None)
        self.assertEqual((none["starts"], none["replaces"], none["fills_hole"], none["gain"]),
                         (True, ["empty TE"], True, 6.0))

    def test_a_kicker_is_compared_as_if_i_had_set_him(self):
        players, starters = owner_today()
        mv = moves_for(players, starters).move(fa("K2", "K", 8.4), "bTE")   # inside KDEF_KEEP of mine
        self.assertTrue(mv["starts"])
        self.assertAlmostEqual(mv["gain"], 0.4, places=6)
        self.assertEqual(mv["replaces"], ["k"])

    def test_a_locked_starter_is_not_replaced(self):
        players, starters = owner_today(McConkey={"locked": True, "game_state": "final", "actual_pts": 4.0})
        mv = moves_for(players, starters, fixed={5: "McConkey"}).move(fa("Star", "WR", 10.2), "bTE")
        self.assertFalse(mv["starts"])                           # 10.2 would beat only McConkey, who has played
        self.assertEqual((mv["gain"], "cover" in mv), (0.0, False))   # a better sub than Etienne counts nothing
        # Nobody in doubt: one plain lineup, and the lock alone keeps McConkey in it.
        sure = {"p_play": 1.0, "exp_pts": 13.3, "injury": {"status": None}}
        players, starters = owner_today(Smith=sure, McConkey={"locked": True, "game_state": "final", "actual_pts": 4.0})
        mv = moves_for(players, starters, fixed={5: "McConkey"}).move(fa("Star", "WR", 10.2), "bTE")
        self.assertEqual((mv["starts"], mv["gain"], mv["replaces"]), (False, 0.0, []))
        free = moves_for(*owner_today(Smith=sure)).move(fa("Star", "WR", 10.2), "bTE")
        self.assertEqual((free["starts"], free["replaces"]), (True, ["McConkey"]))

    def test_the_planner_only_reads_the_roster(self):
        players, starters = owner_today()
        before = copy.deepcopy(players)
        m = moves_for(players, starters)
        m.move(fa("Allgeier", "RB", 9.4), "Etienne")
        m.move(fa("Star", "WR", 12.0), "bTE")
        self.assertEqual(players, before)

    def test_without_auto_subs_there_is_no_planner(self):
        _, starters = owner_today()
        self.assertIsNone(model.week_planner(SLOTS, starters, THU, OFF))
        self.assertIsNone(model.week_planner(SLOTS, starters, THU, None))

    def test_doubt_plays_counts_my_starters_in_doubt_as_playing(self):
        """waivers.doubt_plays (was: test_names_are_short_and_told_apart, on the cover words now gone):
        Smith (65%) counts at his healthy number for waivers; a ruled-out or played starter and the
        bench are untouched, and the roster itself is never changed."""
        players, starters = owner_today()
        out_ = {"id": "Out", "name": "Out", "pos": "WR", "exp_pts": 0.0, "healthy_pts": 9.0, "p_play": 0.0,
                "injury": {"status": "Out"}}
        before = copy.deepcopy(players)
        got = {p["id"]: p for p in waivers.doubt_plays(players + [out_], set(starters) | {"Out"})}
        self.assertEqual(players, before)
        smith = next(p for p in players if p["id"] == "Smith")
        self.assertEqual((got["Smith"]["exp_pts"], got["Smith"]["p_play"], got["Smith"]["injury"]["status"]),
                         (smith["healthy_pts"], 1.0, None))
        self.assertEqual(got["Out"]["exp_pts"], 0.0)              # certain absence: still a hole
        self.assertEqual(waivers.doubt_plays(players, set(starters), {"Smith"}), players)   # played: as he is
        self.assertEqual(waivers.doubt_plays(players, set()), players)                     # bench: as he is
        mv = moves_for(waivers.doubt_plays(players, set(starters)), starters).move(fa("Allgeier", "RB", 9.4), "bTE")
        self.assertEqual((mv["starts"], mv["gain"], "cover" in mv), (False, 0.0, False))

    def test_the_row_words_follow(self):
        players, starters = owner_today()
        imp = imp_of(players, starters, fa("Star", "WR", 12.0), "bTE")   # owner, 11 Dec: a start, not a cover
        row = {"availability": {"status": "free_agent"}}
        waivers.apply_importance(row, imp)
        self.assertTrue(row["importance"]["why"].startswith("Starts now"), row["importance"]["why"])
        target = {"gain": 1.0, "importance": {**imp, "value_dollars": 3.0, "pts_over_lineup": 0.6}}
        self.assertTrue(waivers.plan_target(target))             # he can be the plan's claim
        # Owner, 11 Dec 2026: an add counts only if he plays. The class no longer gates the step (no
        # bench-depth step): a row that plays for me is a step whatever its class; one whose start
        # weeks add under MIN_GAIN is none.
        self.assertTrue(waivers.plan_target({**target, "importance": {**target["importance"], "class": "bench"}}))
        self.assertFalse(waivers.plan_target({**target, "importance": {**target["importance"], "pts_over_lineup": 0.4}}))

    def test_a_listed_pickup_and_a_backup_plan_need_nothing_more(self):
        """The manual plan (starters beyond the auto-sub allowance) reads the game's day and a
        pickup may be in doubt himself: every field the planner reads is on a planner_player."""
        players, starters = owner_today(wr2={"p_play": 0.7, "exp_pts": 7.3, "injury": {"status": "Questionable"}},
                                        McConkey={"p_play": 0.7, "exp_pts": 6.9, "injury": {"status": "Questionable"}})
        m = moves_for(players, starters, settings={"max_subs": 1, "sub_start_time_eligibility": 0})
        for cand in (fa("A", "WR", 9.0), fa("B", "RB", 11.0, 0.6, LATE, "Questionable"), fa("C", "TE", 4.0, ko=THU)):
            mv = m.move(cand, "bTE")
            # A pickup I needn't use never makes this week worse than the roster without the drop.
            self.assertGreaterEqual(mv["own_gain"], 0.0, cand["id"])

    def test_a_pickup_in_doubt_starts_with_his_own_auto_sub_and_says_so(self):
        sure = {"p_play": 1.0, "exp_pts": 13.3, "injury": {"status": None}}
        players, starters = owner_today(Smith=sure)
        risk = fa("Risk", "RB", 14.0, 0.6, LATE, "Questionable")          # 8.4: under every starter's number
        imp = imp_of(players, starters, risk, "bTE")
        self.assertEqual(imp["class"], "starter now")
        self.assertEqual(imp["replaces_now"], ["McConkey"])
        want = 0.6 * 14.0 + 0.4 * 9.8                                      # McConkey (9.8) sits behind him
        self.assertAlmostEqual(imp["pts_over_lineup_week"], round(want - 9.8, 2))
        self.assertIn(f"+2.5 over McConkey · with McConkey as auto-sub {want:.1f}", imp["why"])

    def test_classes(self):
        wk = lambda **kw: {"week": 13, "starts": False, "p_start": 0.0, "gain": 0.5, **kw}  # noqa: E731
        self.assertEqual(BV.classify([wk(cover={"for": "x"})], 13), "bench")   # no "auto-sub" class (owner, 11 Dec)
        self.assertNotIn("auto-sub", BV.CLASSES)
        self.assertEqual(BV.classify([wk(starts=True, cover={"for": "x"})], 13), "starter now")
        self.assertEqual(BV.classify([wk()], 13), "bench")



def _entry(entries, pid):
    return next((e for e in entries if e["player_id"] == pid), None)


def _late(p):
    p.update(_ko=LATE, kickoff_utc=LATE.strftime("%Y-%m-%dT%H:%M:%SZ"), kickoff_sast=sast(LATE))
    return p


class BenchCloseCallOnSlotWorth(unittest.TestCase):
    """Review, 2 Dec 2026: "Close call: Strange 7.6 healthy vs 8.7 for your weakest starter" beside
    a lineup row and an Auto-subs card that put that starter's slot at 11.0. A bench close call is
    measured against each starter's slot worth (model.slot_value), and under auto-subs it never
    talks of holding a starter out (the manual plan's words)."""

    def roster(self, healthy):
        players, starters = owner_today()
        return players + [pl("Strange", "TE", healthy, 0.5, LATE, "Questionable")], starters

    @unittest.mock.patch("waivers.DERIVED_R2", False)   # today's rule; the ON state (owner, 23 Dec 2026) is in tests/test_derived_r2.py
    def test_a_covered_starter_counts_at_his_slot_worth(self):
        players, starters = self.roster(7.6)
        entries, lineup = plan(players, starters)
        self.assertEqual(model.auto_sub_of(entries), {"Smith": "Etienne"})
        self.assertIsNone(_entry(entries, "Strange"))      # 7.6 < 0.85 x 9.6, the weakest slot (te)
        self.assertEqual(started(lineup), sorted(starters))
        # Without auto-subs Smith's slot is his own 8.6, and 7.6 is a close call against it, as before.
        off = _entry(plan(*self.roster(7.6), settings=OFF)[0], "Strange")
        self.assertIn("Close call: Strange 7.6 healthy vs 8.6 for your weakest starter", off["text"])

    def test_a_real_close_call_names_the_weakest_slot(self):
        e = _entry(plan(*self.roster(9.0))[0], "Strange")
        self.assertIn("vs 9.6 for your weakest starter", e["text"])      # te's 9.6, not Smith's bare 8.6
        self.assertLessEqual(len(e["text"]), model.SAY_MAX)

    def test_no_holding_a_starter_out_where_the_league_has_auto_subs(self):
        for settings, held in ((ON, False), (OFF, True)):
            players, starters = self.roster(9.0)
            _late(next(p for p in players if p["id"] == "te"))        # a sound starter who plays as late
            e = _entry(plan(players, starters, settings=settings)[0], "Strange")
            self.assertEqual("holding te out costs" in e["text"], held, e["text"])
            self.assertEqual(bool(e["later_starter"]), held)

    def test_te_slot_and_a_thin_bench(self):
        """Unlike the owner's roster: the covered starter sits in the TE slot, two on the bench.
        Xback is a TE so that he could take Tight's slot: a close call is against the weakest starter
        he could replace (audit 4 Dec 2026, P3; a back can't replace a TE)."""
        slots = ["QB", "RB", "WR", "TE", "FLEX"]
        players = [pl("qb", "QB", 20), pl("rb", "RB", 12), pl("wr", "WR", 11),
                   pl("Tight", "TE", 12.0, 0.5, LATE, "Questionable"), pl("flex", "WR", 9.0),
                   pl("Cover", "TE", 5.0), pl("Xback", "TE", 7.0, 0.6, LATE, "Questionable")]
        starters = ["qb", "rb", "wr", "Tight", "flex"]
        entries, lineup = model._plan_week(players, slots, starters, THU, ON)
        self.assertEqual(model.auto_sub_of(entries), {"Tight": "Cover"})      # slot 8.5
        self.assertIsNone(_entry(entries, "Xback"))                           # 7.0 < 0.85 x 8.5
        self.assertEqual(started(lineup), sorted(starters))
        off = model._plan_week(players, slots, starters, THU, OFF)[0]
        self.assertIn("vs 6.0 for your weakest starter", _entry(off, "Xback")["text"])


S7 = ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX"]
S5 = ["QB", "RB", "WR", "TE", "FLEX"]
NOT_FIRST = {"max_subs": 2, "sub_start_time_eligibility": 1}


class SwapNotAdoptedIsNotNamed(unittest.TestCase):
    """Review, 2 Dec 2026: "Late-swap Henry for Washington at FLEX" and "Henry is your late swap ...
    at FLEX" with Washington in a WR slot and two backs at FLEX: a rearrangement of 6.3 points the
    plan did not adopt (rule 5: 1 point or less), its cost dropped under the cap. A starter's backup
    is named only when the swap is adopted; otherwise the card and the suggestion say no bench player
    fits his slot. With or without auto-subs, any slot."""

    def wr_slot(self):
        ps = [pl("qb", "QB", 20), pl("rb1", "RB", 15), pl("wr1", "WR", 12),
              pl("Qwr", "WR", 6.9, 0.46, LATE, "Questionable"), pl("te", "TE", 9), pl("rb2", "RB", 8.0),
              pl("rb3", "RB", 6.3), pl("Hte", "TE", 5.1, ko=LATE)]
        return ps, S7, ["qb", "rb1", "wr1", "Qwr", "te", "rb2", "rb3"], "Qwr", "Hte", ("WR", "Qwr")

    def te_slot(self):
        """Hurt in his last game (listed Out, 50% to play), in the TE slot; one receiver on the bench."""
        ps = [pl("qb", "QB", 20), pl("rb1", "RB", 15), pl("wr1", "WR", 12),
              pl("Qte", "TE", 10.0, 0.5, LATE, "Out", p_basis="hurt"), pl("fwr", "WR", 6.0),
              pl("Cwr", "WR", 4.5, ko=LATE)]
        return ps, S5, ["qb", "rb1", "wr1", "Qte", "fwr"], "Qte", "Cwr", ("TE", "Qte")

    def test_a_costly_rearrangement_names_no_backup(self):
        for shape in (self.wr_slot, self.te_slot):
            for settings, words in ((OFF, "no bench player can cover him"), (ON, "no bench player can cover him")):
                ps, slots, starters, q, b, where = shape()
                entries, lineup = model._plan_week(ps, slots, starters, THU, settings)
                e = _entry(entries, q)
                self.assertIsNone(e["backup"], e)
                self.assertFalse(e["apply"])
                self.assertNotIn(b, e["text"])
                self.assertIn(words, e["text"].lower())
                self.assertLessEqual(len(e["text"]), model.SAY_MAX)
                self.assertIn(where, lineup)                        # the lineup the page shows
                self.assertEqual(started(lineup), sorted(starters))
                said = SG.week_late_swap({"players": ps, "late_swap": entries})
                self.assertEqual(len(said), 1)
                self.assertNotIn("is your late swap", said[0]["text"])
                self.assertNotIn(b, said[0]["text"] + said[0]["why"])

    def cheap(self):
        """The same shape with a second tight end: moving him to FLEX costs 0.5, so it is adopted."""
        ps = [pl("qb", "QB", 20), pl("rb1", "RB", 15), pl("wr1", "WR", 12),
              pl("Featherstonehaugh", "TE", 10.0, 0.5, LATE, "Questionable"), pl("fwr", "WR", 4.9),
              pl("te2", "TE", 4.4), pl("Longfellow", "WR", 4.5, ko=LATE)]
        return ps, ["qb", "rb1", "wr1", "Featherstonehaugh", "fwr"]

    def test_an_adopted_swap_is_named_with_its_cost(self):
        for settings, lead in ((OFF, "Start Featherstonehaugh at FLEX"),
                               (NOT_FIRST, "Late-swap Longfellow (4.5, Sun 23:05) for Featherstonehaugh at FLEX")):
            ps, starters = self.cheap()
            plain = model._fill(ps, S5, set(starters))
            entries, lineup = model._plan_late(ps, S5, list(plain), starters, THU, settings)
            e = _entry(entries, "Featherstonehaugh")
            self.assertTrue(e["apply"])
            self.assertEqual(e["backup"]["player_id"], "Longfellow")
            self.assertTrue(e["text"].startswith(lead), e["text"])
            self.assertIn("costs 0.5", e["text"])                   # never the part the cap drops
            self.assertLessEqual(len(e["text"]), model.SAY_MAX)
            self.assertIn(("FLEX", "Featherstonehaugh"), lineup)
            self.assertIn(("TE", "te2"), lineup)
            said = SG.week_late_swap({"players": ps, "late_swap": entries})[0]
            self.assertIn("Longfellow is your late swap", said["text"])

    def test_the_suggestion_never_names_a_swap_that_was_not_adopted(self):
        """An older board's entry (a team not rebuilt keeps its last good board)."""
        ps, slots, starters, q, b, _ = self.wr_slot()
        old = {"kind": "late_swap", "player_id": q, "name": q, "in_suggested_lineup": True, "apply": False,
               "kickoff_utc": LATE.strftime("%Y-%m-%dT%H:%M:%SZ"), "text": "Qwr 46% to play, 6.9 healthy.",
               "backup": {"player_id": b, "name": b, "slot": "FLEX", "kickoff_sast": sast(LATE), "cost_pts": 6.3}}
        said = SG.week_late_swap({"players": ps, "late_swap": [old]})[0]
        self.assertEqual(said["text"], "Questionable Qwr: no later backup on your bench")
        self.assertIn("is your late swap", SG.week_late_swap({"players": ps, "late_swap": [{**old, "apply": True}]})[0]["text"])


class WeekMovesLockedDrop(unittest.TestCase):
    """A drop whose game has kicked off keeps his banked points and his spot this week (waivers.WeekMoves.gone),
    as DropCost counts him: the pickup's this-week gain never comes from replacing him (key-role r3 replay, team 10:
    "+3.5 over" a kicked-off starter)."""

    @staticmethod
    def plan(players, also_set=()):
        # one WR spot; a kicked-off player keeps it, else the best number takes it
        locked = [p for p in players if p.get("locked")]
        best = locked[0] if locked else max(players, key=lambda p: p.get("exp_pts") or 0.0)
        return {"worth": best["exp_pts"], "lineup": [("WR", best["id"])], "subs": {}, "slots": {}}

    def test_kicked_off_drop_frees_no_spot(self):
        mine = [{"id": "a", "name": "Al Locked", "pos": "WR", "exp_pts": 7.7, "locked": True},
                {"id": "b", "name": "Bo Bench", "pos": "WR", "exp_pts": 5.0}]
        cand = {"id": "g", "name": "Gil Pickup", "pos": "WR", "exp_pts": 11.2}
        m = waivers.WeekMoves(self.plan, mine).move(cand, "a")
        self.assertEqual(m["gain"], 0.0)
        self.assertFalse(m["starts"])
        self.assertEqual(m["replaces"], [])

    def test_unlocked_drop_still_frees_his_spot(self):
        mine = [{"id": "a", "name": "Al Open", "pos": "WR", "exp_pts": 7.7},
                {"id": "b", "name": "Bo Bench", "pos": "WR", "exp_pts": 5.0}]
        cand = {"id": "g", "name": "Gil Pickup", "pos": "WR", "exp_pts": 11.2}
        m = waivers.WeekMoves(self.plan, mine).move(cand, "a")
        self.assertAlmostEqual(m["gain"], 3.5)
        self.assertTrue(m["starts"])


if __name__ == "__main__":
    unittest.main()
