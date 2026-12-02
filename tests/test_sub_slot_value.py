"""A lineup slot's worth with an auto-sub behind its starter (scripts/model.slot_value):
chance he plays x his value if he plays + (1 - chance) x the sub's number. Every view that compares
or sums a starter's this-week number uses it: the lineup choice (model._plan_week), the change line
and close calls (suggestions), waiver lineup importance (bid_value.covered_lineup) and this week's
matchup odds (sim). Synthetic players only; the owner's names only label the shapes."""
import os
import sys
import unittest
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
        now = ko + timedelta(hours=1, minutes=45)    # half of a 3.5-hour game left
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

    def test_the_starter_he_displaces_is_his_sub_with_nobody_else_on_the_bench(self):
        """Review, 2 Dec 2026: the natural sub is the starter he would displace. No third bench
        player: Doubt 13.0 if he plays, 55% (7.2); McConkey 10.4. Doubt with McConkey behind him is
        0.55 x 13 + 0.45 x 10.4 = 11.83, +1.43 over starting McConkey."""
        players, starters = owner_today(Smith={"injury": {"status": None}, "p_play": 1.0, "exp_pts": 13.3},
                                        McConkey={"exp_pts": 10.4, "healthy_pts": 10.4})
        players = [p for p in players if p["id"] not in ("Etienne", "bTE")]
        players.append(pl("Doubt", "WR", 13.0, 0.55, LATE, "Questionable"))
        swaps, lineup = plan(players, starters)
        self.assertIn("Doubt", started(lineup))
        e = next(e for e in swaps if e["player_id"] == "Doubt")
        self.assertEqual(e["kind"], "auto_sub")
        benched = next(p for p in players if p["id"] not in started(lineup))
        self.assertEqual((e["sub"]["player_id"], benched["exp_pts"]), (benched["id"], 10.4))
        by_id = {p["id"]: p for p in players}
        self.assertAlmostEqual(model.lineup_worth(lineup, swaps, by_id)
                               - sum(by_id[i]["exp_pts"] for i in starters), 0.55 * 13.0 + 0.45 * 10.4 - 10.4)
        # A bench player nobody would use as a sub changes nothing (it used to decide the lineup).
        players.append(pl("spare", "TE", 0.5))
        self.assertEqual(started(plan(players, starters)[1]), started(lineup))

    def two_qbs(self, healthy=26.0, chance=0.7):
        """Two QBs, one slot: the bench QB is in doubt, 26.0 if he plays at 70% (18.2), against a
        sound 20.0 starter. Nobody else is in doubt."""
        players, starters = owner_today(Smith={"injury": {"status": None}, "p_play": 1.0, "exp_pts": 13.3})
        for p in players:
            if p["id"] == "qb":
                p["matrix"] = {"x": 1}
        players.append(pl("qb2", "QB", healthy, chance, LATE, "Questionable", matrix={"x": 1}))
        return players, starters

    def test_a_quarterback_in_doubt_starts_with_the_other_quarterback_behind_him(self):
        """With two QBs the only possible sub is the one who would otherwise start:
        0.7 x 26 + 0.3 x 20 = 24.2 against 20.0."""
        players, starters = self.two_qbs()
        swaps, lineup = plan(players, starters)
        self.assertEqual(dict((s, i) for s, i in lineup)["QB"], "qb2")
        e = next(e for e in swaps if e["player_id"] == "qb2")
        self.assertEqual((e["kind"], e["sub"]["player_id"]), ("auto_sub", "qb"))
        model.attach_slot_values(players, swaps)
        self.assertEqual(next(p for p in players if p["id"] == "qb2")["slot_value"]["pts"], 24.2)
        # 21 if he plays: 0.7 x 21 + 0.3 x 20 = 20.7, +0.7: still worth it. 20.6: +0.42, not.
        self.assertEqual(dict(plan(*self.two_qbs(21.0))[1])["QB"], "qb2")
        self.assertEqual(dict(plan(*self.two_qbs(20.6))[1])["QB"], "qb")
        # No auto-subs in the league: the sound QB starts.
        self.assertEqual(dict(plan(*self.two_qbs(), settings=OFF)[1])["QB"], "qb")

    def test_a_quarterback_we_cannot_value_is_never_part_of_a_switch(self):
        """A QB without a value from our model keeps Sleeper's order (_keep_qbs); the slot rule
        ranks on points, so it leaves him alone, in the lineup or on the bench."""
        players, starters = self.two_qbs()
        for p in players:
            if p["id"] == "qb":
                p.pop("matrix")              # Sleeper's starter, no value: he keeps his slot
        self.assertEqual(dict(plan(players, starters)[1])["QB"], "qb")
        players, starters = self.two_qbs()
        for p in players:
            if p["id"] == "qb2":
                p.pop("matrix")              # the bench QB has no value: he is not started
        self.assertEqual(dict(plan(players, starters)[1])["QB"], "qb")

    def test_a_kicker_in_doubt_starts_with_the_other_kicker_behind_him(self):
        """Any position the lineup ranks on points: K 8.0 at 60% (4.8) with a sound 7.0 K on the
        roster is 0.6 x 8 + 0.4 x 7 = 7.6, +0.6 over starting the 7.0."""
        players, starters = owner_today(Smith={"injury": {"status": None}, "p_play": 1.0, "exp_pts": 13.3},
                                        k={"healthy_pts": 7.0, "exp_pts": 7.0})
        players.append(pl("k2", "K", 8.0, 0.6, LATE, "Questionable"))
        swaps, lineup = plan(players, starters)
        self.assertEqual(dict(lineup)["K"], "k2")
        self.assertEqual(next(e for e in swaps if e["player_id"] == "k2")["sub"]["player_id"], "k")
        self.assertEqual(dict(plan(players, starters, OFF)[1])["K"], "k")

    def late_te(self):
        """The league bars a sub who plays first. The TE in doubt (20 if he plays, 50%: 10.0) plays
        late in the TE slot; the only other late player is a starter, the FLEX TE (9.0). Benching
        him for the early WR (8.8) costs 0.2 and buys a 0.5 x 9.0 cover."""
        ps = [pl("te", "TE", 20.0, 0.5, LATE, "Questionable"), pl("te2", "TE", 9.0, ko=LATE),
              pl("wr", "WR", 12.0), pl("wrb", "WR", 8.8)]
        return ps, ["te", "wr", "te2"], ["TE", "WR", "FLEX"]

    def test_a_sound_starter_is_benched_when_he_is_the_only_possible_sub(self):
        players, starters, slots = self.late_te()
        rule = {**ON, "sub_start_time_eligibility": 1}
        swaps, lineup = model._plan_week(players, slots, starters, THU, rule)
        self.assertEqual(started(lineup), ["te", "wr", "wrb"])
        e = next(e for e in swaps if e["player_id"] == "te")
        self.assertEqual((e["kind"], e["sub"]["player_id"]), ("auto_sub", "te2"))
        # Where a sub may play first, the early WR on the bench covers him: nobody moves.
        swaps, lineup = model._plan_week(players, slots, starters, THU, ON)
        self.assertEqual(started(lineup), sorted(starters))
        self.assertEqual(next(e for e in swaps if e["player_id"] == "te")["sub"]["player_id"], "wrb")

    def test_a_locked_starter_is_never_benched_and_a_locked_player_never_started(self):
        players, starters, slots = self.late_te()
        rule = {**ON, "sub_start_time_eligibility": 1}
        next(p for p in players if p["id"] == "te2")["locked"] = True       # his game has kicked off
        _, lineup = model._plan_week(players, slots, starters, THU, rule, fixed={2: "te2"})
        self.assertEqual(started(lineup), sorted(starters))
        players, starters, slots = self.late_te()
        next(p for p in players if p["id"] == "wrb")["locked"] = True
        _, lineup = model._plan_week(players, slots, starters, THU, rule, exclude={"wrb"})
        self.assertEqual(started(lineup), sorted(starters))

    def test_a_pair_that_can_no_longer_be_set_never_pays_for_a_switch(self):
        """A bench player in doubt can't lean on a sub whose game has kicked off: that pair could
        only have been set while both were still to play, and he was on the bench. Doubt, 10.5 if
        he plays at 55% (5.8): with the weakest starter (McConkey 9.8) behind him 10.2, +0.4, no
        switch; Etienne's 30 points already scored must not make it 19.3."""
        players, starters = owner_today(Smith={"injury": {"status": None}, "p_play": 1.0, "exp_pts": 13.3},
                                        Etienne={"_ko": THU, "locked": True, "game_state": "final", "actual_pts": 30.0,
                                                 "exp_pts": 12.0, "healthy_pts": 12.0})
        players = [p for p in players if p["id"] != "bTE"]
        players.append(pl("Doubt", "WR", 10.5, 0.55, LATE, "Questionable"))
        _, lineup = model._plan_week(players, SLOTS, starters, THU, ON, exclude={"Etienne"})
        self.assertNotIn("Doubt", started(lineup))
        # The planner would call that pair "locked in" if he were started: that is what is not counted.
        forced = [(s, "Doubt" if i == "McConkey" else i) for s, i in lineup]
        sw, lu = model._plan_late(players, SLOTS, forced, starters, THU, ON, exclude={"Etienne"})
        e = next(e for e in sw if e["player_id"] == "Doubt")
        self.assertTrue(e["locked_in"])
        by_id = {p["id"]: p for p in players}
        self.assertGreater(model.lineup_worth(lu, sw, by_id), model.lineup_worth(lu, sw, by_id, set_now=True) + 5)

    def test_nobody_in_doubt_no_switch_is_tried(self):
        players, starters = owner_today(Smith={"injury": {"status": None}, "p_play": 1.0, "exp_pts": 13.3})
        _, lineup = plan(players, starters)
        self.assertEqual(model._switches(players, lineup, SLOTS, {}, set(), []), [])
        self.assertEqual(self.plans(players, starters), 1)

    def plans(self, players, starters, settings=ON):
        calls = []
        real = model._plan_late

        def counted(*a, **k):
            calls.append(1)
            return real(*a, **k)
        model._plan_late = counted
        try:
            plan(players, starters, settings)
        finally:
            model._plan_late = real
        return len(calls)

    def test_a_fixed_number_of_rounds(self):
        """One plain pass, then at most max_subs rounds; a round tries each single start/bench
        switch once (at most bench x starters) and the first round that adopts nothing is the last."""
        players, starters = owner_today(Smith={"injury": {"status": None}, "p_play": 1.0, "exp_pts": 13.3})
        players += [pl("Doubt", "WR", 16.0, 0.55, LATE, "Questionable"),
                    pl("Doubt2", "RB", 15.0, 0.6, LATE, "Questionable"),
                    pl("Doubt3", "WR", 14.0, 0.6, LATE, "Questionable")]
        bench, skill = 5, 6
        for subs in (1, 2, 3):
            n = self.plans(players, starters, {**ON, "max_subs": subs})
            self.assertLessEqual(n, 1 + subs * bench * skill)
            _, lineup = plan(players, starters, {**ON, "max_subs": subs})
            new = [x for x in started(lineup) if x not in starters]
            self.assertLessEqual(len(new), subs)
        self.assertEqual(sorted(x for x in started(plan(players, starters)[1]) if x not in starters), ["Doubt", "Doubt2"])
        # Each round's switch must gain SLOT_SWITCH_MIN on the lineup in hand, so the result never
        # loses to the plain plan, and running it again from the same inputs gives the same lineup.
        by_id = {p["id"]: p for p in players}
        s0, l0 = plan(players, starters, OFF)
        s1, l1 = plan(players, starters)
        self.assertGreaterEqual(model.lineup_worth(l1, s1, by_id),
                                model.lineup_worth(l0, [], by_id) + 2 * model.SLOT_SWITCH_MIN)
        self.assertEqual(plan(players, starters)[1], l1)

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

    def test_attach_says_the_slot_in_one_clause(self):
        players, starters = owner_today()
        swaps, _ = plan(players, starters)
        model.attach_slot_values(players, swaps)
        e = next(e for e in swaps if e["player_id"] == "Smith")
        smith = next(p for p in players if p["id"] == "Smith")
        want = round(0.65 * 13.3 + 0.35 * 8.0, 1)
        self.assertEqual((e["slot_pts"], smith["slot_value"]["pts"], smith["slot_value"]["sub_id"]),
                         (want, want, "Etienne"))
        self.assertTrue(e["text"].endswith(f"With Etienne behind him, Smith's slot is worth about {want:.1f} "
                                           f"(8.6 on his own)."), e["text"])
        others = [p for p in players if p["id"] != "Smith"]
        self.assertFalse(any("slot_value" in p for p in others))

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

    def test_a_locked_in_pair_says_the_slot_as_a_condition(self):
        """His sub has kicked off: the card can only say "if you set him", so the slot clause does too."""
        players, _ = owner_today()
        e = {"kind": "auto_sub", "player_id": "Smith", "locked_in": True, "sub": {"player_id": "Etienne"},
             "text": ("If you set Etienne as Smith's auto-sub, the pair is locked in since Etienne kicked off. "
                      "If you didn't set one, set bTE (3.0) as his auto-sub before Sun.")}
        model.attach_slot_values(players, [e])
        want = round(0.65 * 13.3 + 0.35 * 8.0, 1)
        self.assertEqual(e["text"], "If you set Etienne as Smith's auto-sub, the pair is locked in since Etienne "
                                    f"kicked off. If you set Etienne, Smith's slot is worth about {want:.1f} (8.6 on "
                                    "his own). If you didn't set one, set bTE (3.0) as his auto-sub before Sun.")
        self.assertNotIn("behind him", e["text"])

    def test_no_clause_when_the_slot_is_his_own_number(self):
        players, starters = owner_today(Smith={"p_play": 1.0, "exp_pts": 13.3})
        swaps, _ = plan(players, starters)
        before = [dict(e) for e in swaps]
        model.attach_slot_values(players, swaps)
        e = next(e for e in swaps if e["player_id"] == "Smith")
        self.assertEqual(e["text"], next(x for x in before if x["player_id"] == "Smith")["text"])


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
        self.assertIn("Close: Smith over Etienne", why)          # on bare numbers it is close
        P["fx1"]["slot_value"] = {"pts": 14.0, "sub_id": "bn2", "sub_name": "Tyler Warren"}
        why = SG.week_lineup(b)[0]["why"]
        self.assertNotIn("Close:", why)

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
        self.assertIn("Close: Smith over Etienne", SG.week_lineup(b)[0]["why"])     # Warren is the sub: still close
        P["fx1"]["slot_value"].update(sub_id="bn1", sub_name="Travis Etienne Jr.")
        b["late_swap"][0]["sub"] = {"player_id": "bn1", "name": "Travis Etienne Jr."}
        why = SG.week_lineup(b)[0]["why"]
        self.assertNotIn("Close:", why)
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
                return real(*a, **kw)
            inp = fixtures.inputs()
            inp.league["settings"] = {**inp.league["settings"], **settings}
            inp.sleeper_players["6"].update(injury_status="Questionable", injury_body_part="Hamstring")
            with mock.patch.object(BV, "importance", spy):
                return model.build_board(inp), calls
        cls.on, cls.on_calls = build({"max_subs": 2})
        cls.off, cls.off_calls = build({})

    def test_waivers_get_the_covers(self):
        P = {p["id"]: p for p in self.on["players"]}
        sv = P["6"]["slot_value"]
        self.assertTrue(self.on_calls)
        for c in self.on_calls:
            self.assertEqual(c, {"6": {"sub": sv["sub_id"], "pts": sv["pts"]}})
        self.assertTrue(self.off_calls)
        self.assertTrue(all(c is None for c in self.off_calls))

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


if __name__ == "__main__":
    unittest.main()
