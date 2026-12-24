"""Rule 5 with Sleeper's Player AutoSubs (scripts/model._auto_subs): a starter in doubt gets an
auto-sub, in the slot that makes the best bench player eligible, instead of a manual late swap.

Synthetic rosters only. Sleeper's rules (help article "How does Player AutoSubs work?"): max_subs
a week; the sub must qualify for the starter's slot; one sub per starter; both games still to come;
optional "sub may not play before the starter" (sub_start_time_eligibility, our reading)."""
import json
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
sys.path.insert(0, os.path.dirname(__file__))

import model  # noqa: E402
import suggestions as SG  # noqa: E402
from sources import sast  # noqa: E402

SLOTS = ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"]
THU = datetime(2026, 12, 4, 1, 15, tzinfo=timezone.utc)
SUN = datetime(2026, 12, 6, 18, 0, tzinfo=timezone.utc)
LATE = SUN + timedelta(hours=3, minutes=25)
SNF = SUN + timedelta(hours=7, minutes=20)
MON = SUN + timedelta(days=1, hours=7)
ON = {"max_subs": 2, "sub_start_time_eligibility": 0, "sub_lock_if_starter_active": 0}


def pl(pid, pos, pts, ko=SUN, status=None, locked=False, **kw):
    return {"id": pid, "name": pid, "pos": pos, "exp_pts": pts, "healthy_pts": pts, "_ko": ko,
            "kickoff_utc": ko.strftime("%Y-%m-%dT%H:%M:%SZ"), "kickoff_sast": sast(ko), "weekday_et": "x",
            "game_id": pid, "bye": False, "on_ir": False, "injury": {"status": status}, "locked": locked, **kw}


def plan(players, starters, settings=ON, first_lock=THU, planner=None):
    """The same lock constraints build_board applies, then the rule-5 planner."""
    locked = {p["id"] for p in players if p["locked"]}
    fixed = {i: pid for i, pid in enumerate(starters) if pid in locked}
    exclude = locked - set(fixed.values())
    lineup = model._fill(players, SLOTS, set(starters), fixed=fixed, exclude=exclude)
    if planner is None:
        entries, final = model._plan_late(players, SLOTS, list(lineup), starters, first_lock, settings,
                                          fixed=fixed, exclude=exclude)
    else:
        entries, final = planner(players, SLOTS, list(lineup), starters, first_lock, fixed=fixed, exclude=exclude)
    return lineup, entries, final


def owner_shape(**over):
    """A questionable WR in a WR slot, another WR in FLEX, the best bench player an RB."""
    ps = {p["id"]: p for p in [
        pl("qb", "QB", 20), pl("rb1", "RB", 15), pl("Smith", "WR", 14, status="Questionable"),
        pl("wr2", "WR", 13), pl("te", "TE", 9), pl("rb2", "RB", 11), pl("McConkey", "WR", 10.5, LATE),
        pl("k", "K", 8), pl("def", "DEF", 7),
        pl("Etienne", "RB", 9.6, LATE), pl("bWR", "WR", 6.0, MON), pl("bTE", "TE", 4.0)]}
    for k, v in over.items():
        ps[k].update(v)
    starters = ["qb", "rb1", "Smith", "wr2", "te", "rb2", "McConkey", "k", "def"]
    return list(ps.values()), starters


def ids(lineup):
    return sorted(pid for _, pid in lineup if pid)


def total(lineup, players):
    P = {p["id"]: p for p in players}
    return round(sum(P[pid]["exp_pts"] for _, pid in lineup if pid), 6)


def auto(entries):
    return [e for e in entries if e["kind"] == "auto_sub"]


class Settings(unittest.TestCase):
    def test_max_subs_is_read_live(self):
        for s, n in (({"max_subs": 2}, 2), ({"max_subs": "1"}, 1), ({"max_subs": 0}, 0), ({}, 0), (None, 0),
                     ({"max_subs": None}, 0), ({"max_subs": "x"}, 0), ({"max_subs": -1}, 0)):
            self.assertEqual(model.auto_subs_allowed(s), n, s)

    def test_game_time_rule_reading(self):
        self.assertFalse(model.sub_must_not_play_first({"sub_start_time_eligibility": 0}))
        self.assertFalse(model.sub_must_not_play_first({}))
        self.assertFalse(model.sub_must_not_play_first(None))
        self.assertTrue(model.sub_must_not_play_first({"sub_start_time_eligibility": 1}))


class OwnerShape(unittest.TestCase):
    def setUp(self):
        self.players, starters = owner_shape()
        self.before, self.entries, self.final = plan(self.players, starters)
        self.e = next(e for e in self.entries if e["player_id"] == "Smith")

    def test_he_moves_to_flex_and_the_rb_is_his_sub(self):
        e = self.e
        self.assertEqual(e["kind"], "auto_sub")
        self.assertEqual((e["slot"], e["from_slot"]), ("FLEX", "WR"))
        self.assertEqual(e["swap_with"]["player_id"], "McConkey")
        self.assertEqual(e["sub"]["player_id"], "Etienne")
        self.assertEqual(e["sub"]["pos"], "RB")
        self.assertFalse(e["sub"]["in_doubt"])
        self.assertEqual((e["auto_subs_allowed"], e["auto_subs_used"]), (2, 1))

    def test_the_lineup_shows_the_move_with_the_same_players_and_total(self):
        slot_of = {pid: sl for sl, pid in self.final if pid}
        self.assertEqual(slot_of["Smith"], "FLEX")
        self.assertEqual(slot_of["McConkey"], "WR")
        self.assertEqual(ids(self.final), ids(self.before))
        self.assertEqual(total(self.final, self.players), total(self.before, self.players))
        self.assertNotIn("Etienne", slot_of)                       # the sub stays on the bench

    def test_text(self):
        self.assertEqual(self.e["text"], "Move Smith to FLEX, McConkey to WR; auto-sub Etienne by Sun 20:00.")
        self.assertNotIn("swap in", self.e["text"])

    def test_deadline_is_the_earliest_kickoff_of_the_pair_and_the_partner(self):
        self.assertEqual(self.e["deadline_utc"], model.iso(SUN))
        self.assertIn(f"by {model._when(SUN)}.", self.e["text"])
        # Both of the pair later than the starter: Smith's own kickoff still decides.
        players, starters = owner_shape(Smith={"_ko": MON, "kickoff_utc": "2026-12-08T01:00:00Z"},
                                        McConkey={"_ko": MON}, Etienne={"_ko": SNF})
        _, entries, _ = plan(players, starters)
        e = next(e for e in entries if e["player_id"] == "Smith")
        self.assertEqual(e["deadline_utc"], model.iso(SNF))

    def test_json_round_trip(self):
        self.assertEqual(json.loads(json.dumps(self.entries)), self.entries)

    def test_settings_recorded(self):
        self.assertEqual(self.e["settings"], ON)
        self.assertFalse(self.e["sub_not_before_starter"])


class SlotChoice(unittest.TestCase):
    def test_no_move_when_his_own_slot_has_the_best_sub(self):
        players, starters = owner_shape(bWR={"exp_pts": 10.0, "healthy_pts": 10.0})
        before, entries, final = plan(players, starters)
        e = auto(entries)[0]
        self.assertIsNone(e["from_slot"])
        self.assertIsNone(e["swap_with"])
        self.assertEqual((e["slot"], e["sub"]["player_id"]), ("WR", "bWR"))
        self.assertEqual(final, before)
        self.assertEqual(e["text"], "Auto-sub bWR for Smith by Sun 20:00.")

    def test_a_tie_keeps_him_where_he_is(self):
        players, starters = owner_shape(bWR={"exp_pts": 9.6, "healthy_pts": 9.6})
        before, entries, final = plan(players, starters)
        self.assertIsNone(auto(entries)[0]["from_slot"])
        self.assertEqual(final, before)

    def test_qb_takes_only_a_qb(self):
        players, starters = owner_shape(qb={"injury": {"status": "Questionable"}})
        players.append(pl("qb2", "QB", 12.0, LATE))
        _, entries, _ = plan(players, starters)
        e = next(e for e in entries if e["player_id"] == "qb")
        self.assertEqual((e["slot"], e["sub"]["player_id"]), ("QB", "qb2"))
        # No bench QB: no auto-sub (the RB can't take a QB slot); the manual plan, saying so.
        players = [p for p in players if p["id"] != "qb2"]
        _, entries, _ = plan(players, starters)
        e = next(e for e in entries if e["player_id"] == "qb")
        self.assertEqual(e["kind"], "late_swap")
        self.assertEqual(e["auto_sub"], "none_eligible")
        self.assertEqual(e["text"], "Auto-sub a free agent for qb by Sun 20:00. No bench player can cover him.")

    def test_te_takes_only_a_te_when_no_flex_te_can_trade_places(self):
        players, starters = owner_shape(te={"injury": {"status": "Questionable"}})
        _, entries, final = plan(players, starters)
        e = next(e for e in entries if e["player_id"] == "te")
        self.assertEqual((e["slot"], e["sub"]["player_id"]), ("TE", "bTE"))   # Etienne (9.6) can't sit at TE


class GameTimeRule(unittest.TestCase):
    def players(self):
        players, starters = owner_shape(Etienne={"_ko": THU + timedelta(hours=1)})   # plays before Smith
        return players, starters

    def test_off_the_earlier_sub_is_allowed(self):
        players, starters = self.players()
        _, entries, _ = plan(players, starters)
        self.assertEqual(auto(entries)[0]["sub"]["player_id"], "Etienne")
        self.assertIn(f"by {model._when(THU + timedelta(hours=1))}.", auto(entries)[0]["text"])

    def test_on_only_a_sub_who_plays_no_earlier(self):
        players, starters = self.players()
        _, entries, _ = plan(players, starters, settings={**ON, "sub_start_time_eligibility": 1})
        e = auto(entries)[0]
        self.assertEqual(e["sub"]["player_id"], "bWR")
        self.assertTrue(e["sub_not_before_starter"])
        self.assertIsNone(e["from_slot"])


class Sharing(unittest.TestCase):
    def test_a_sub_is_never_used_twice(self):
        # Two receivers in doubt, one bench player who fits either.
        players, starters = owner_shape(wr2={"injury": {"status": "Questionable"}})
        players = [p for p in players if p["id"] not in ("bWR",)]
        _, entries, _ = plan(players, starters)
        subs = [e["sub"]["player_id"] for e in auto(entries)]
        self.assertEqual(subs, ["Etienne"])
        other = next(e for e in entries if e["player_id"] == "wr2")
        self.assertEqual(other["kind"], "late_swap")
        self.assertEqual(other["auto_sub"], "none_eligible")
        # bTE plays as late, but only in a lineup 11.0 worse: a swap rule 5 does not adopt is not named.
        self.assertEqual(other["text"], "Auto-sub a free agent for wr2 by Sun 20:00. No bench player can cover him.")
        self.assertIsNone(other["backup"])
        self.assertNotEqual((other.get("backup") or {}).get("player_id"), "Etienne")

    def test_the_text_names_who_holds_the_only_sub(self):
        players, starters = owner_shape(wr2={"injury": {"status": "Questionable"}})
        players = [p for p in players if p["id"] not in ("Etienne", "bTE")]   # bWR fits either receiver
        _, entries, _ = plan(players, starters)
        self.assertEqual([e["sub"]["player_id"] for e in auto(entries)], ["bWR"])
        other = next(e for e in entries if e["player_id"] == "wr2")
        self.assertEqual(other["text"], "Auto-sub a free agent for wr2 by Sun 20:00. bWR covers Smith.")

    def test_more_in_doubt_than_max_subs(self):
        players, starters = owner_shape(wr2={"injury": {"status": "Questionable"}})
        _, entries, _ = plan(players, starters, settings={**ON, "max_subs": 1})
        a = auto(entries)
        self.assertEqual([e["player_id"] for e in a], ["Smith"])          # the higher value gets the sub
        self.assertEqual(a[0]["auto_subs_used"], 1)
        rest = next(e for e in entries if e["player_id"] == "wr2")
        self.assertEqual((rest["kind"], rest["auto_sub"]), ("late_swap", "none_left"))
        self.assertEqual(rest["text"], "Late-swap bWR (6.0, Tue 03:00) for wr2 at WR. wr2 13.0 healthy; auto-subs used on Smith.")
        # The manual plan never names the auto-sub as his backup.
        self.assertNotEqual((rest.get("backup") or {}).get("player_id"), a[0]["sub"]["player_id"])

    def test_two_subs_two_starters(self):
        players, starters = owner_shape(wr2={"injury": {"status": "Questionable"}})
        _, entries, final = plan(players, starters)
        a = auto(entries)
        self.assertEqual(len(a), 2)
        self.assertEqual(len({e["sub"]["player_id"] for e in a}), 2)
        self.assertTrue(all(e["auto_subs_used"] == 2 for e in a))
        slot_of = {}
        for i, (sl, pid) in enumerate(final):
            slot_of.setdefault(pid, sl)
        for e in a:
            self.assertEqual(slot_of[e["player_id"]], e["slot"])


class Locks(unittest.TestCase):
    def test_a_locked_player_never_moves_and_is_never_a_sub(self):
        # McConkey's FLEX is locked (he played Thursday) and Etienne played Thursday on the bench.
        players, starters = owner_shape(McConkey={"_ko": THU, "locked": True},
                                        Etienne={"_ko": THU, "locked": True})
        before, entries, final = plan(players, starters, first_lock=THU)
        e = next(e for e in entries if e["player_id"] == "Smith")
        self.assertNotEqual((e.get("sub") or {}).get("player_id"), "Etienne")
        self.assertNotEqual((e.get("swap_with") or {}).get("player_id"), "McConkey")
        i = starters.index("McConkey")
        self.assertEqual(final[[pid for _, pid in before].index("McConkey")][1], "McConkey")
        self.assertIn(("FLEX", "McConkey"), final)
        self.assertEqual(i, 6)

    def test_nothing_after_kickoff(self):
        players, starters = owner_shape(Smith={"_ko": THU, "locked": True})
        _, entries, _ = plan(players, starters, first_lock=THU)
        self.assertEqual([e for e in entries if e["player_id"] == "Smith"], [])


class SubInDoubt(unittest.TestCase):
    def test_only_as_a_last_resort_with_the_words(self):
        # A sound sub who projects less still beats one in doubt.
        players, starters = owner_shape(Etienne={"injury": {"status": "Questionable"}})
        _, entries, _ = plan(players, starters)
        e = next(e for e in entries if e["player_id"] == "Smith")
        self.assertEqual(e["sub"]["player_id"], "bWR")
        self.assertNotIn("sound sub", e["text"])
        self.assertNotIn("Questionable", e["text"])
        # Nobody sound fits: the questionable one, and the text says so.
        players = [p for p in players if p["id"] not in ("bWR", "bTE")]   # bTE could take a FLEX
        _, entries, _ = plan(players, starters)
        e = next(e for e in entries if e["player_id"] == "Smith")
        self.assertEqual(e["sub"]["player_id"], "Etienne")
        self.assertTrue(e["sub"]["in_doubt"])
        self.assertEqual(e["text"], "Move Smith to FLEX, McConkey to WR; auto-sub Etienne (Questionable) by Sun 20:00. No sound sub fits.")

    def test_ruled_out_ir_bye_and_zero_are_never_subs(self):
        for kw in ({"injury": {"status": "Out"}}, {"injury": {"status": "Doubtful"}}, {"on_ir": True},
                   {"bye": True}, {"exp_pts": 0.0}, {"_ko": None}):
            players, starters = owner_shape(Etienne=kw)
            _, entries, _ = plan(players, starters)
            e = next(e for e in entries if e["player_id"] == "Smith")
            self.assertNotEqual((e.get("sub") or {}).get("player_id"), "Etienne", kw)


class DirectGuards(unittest.TestCase):
    """Guards that build_board's locks (fixed / exclude) also cover: the planner holds them itself."""

    def test_a_locked_partner_or_sub_is_refused_even_without_the_lock_lists(self):
        for locked in ("McConkey", "Etienne"):
            players, starters = owner_shape(**{locked: {"locked": True}})
            lineup = model._fill(players, SLOTS, set(starters))
            entries, final = model._auto_subs(players, SLOTS, list(lineup), starters, THU, ON)
            e = next(e for e in entries if e["player_id"] == "Smith")
            self.assertNotEqual((e.get("swap_with") or {}).get("player_id"), "McConkey", locked)
            if locked == "Etienne":   # he has kicked off: only "locked in, if you set him", never a fresh sub
                self.assertTrue(e["locked_in"])
                self.assertEqual(e["sub"]["player_id"], "Etienne")
                self.assertTrue(e["text"].startswith("Locked if set: Etienne covers Smith."), e["text"])
                self.assertNotIn("Auto-sub Etienne", e["text"])
            else:
                self.assertFalse(e["locked_in"])
            self.assertIn(("FLEX", "McConkey"), final)

    def test_sound_first_across_slots_on_unnested_flexes(self):
        # WRRB_FLEX next to REC_FLEX: the RB in doubt fits only his slot, the sound TE only the other.
        slots = ["WRRB_FLEX", "REC_FLEX"]
        players = [pl("Q", "WR", 12, status="Questionable"), pl("w2", "WR", 10),
                   pl("rbQ", "RB", 9, status="Questionable"), pl("teS", "TE", 5)]
        lineup = [("WRRB_FLEX", "Q"), ("REC_FLEX", "w2")]
        entries, final = model._auto_subs(players, slots, lineup, ["Q", "w2"], THU, ON)
        e = next(e for e in entries if e["player_id"] == "Q")
        self.assertEqual((e["slot"], e["sub"]["player_id"]), ("REC_FLEX", "teS"))
        self.assertEqual(final, [("WRRB_FLEX", "w2"), ("REC_FLEX", "Q")])

    def test_a_zero_projection_is_no_sub(self):
        players, starters = owner_shape(qb={"injury": {"status": "Questionable"}})
        players.append(pl("qb2", "QB", 0.0, LATE))
        _, entries, _ = plan(players, starters)
        e = next(e for e in entries if e["player_id"] == "qb")
        self.assertEqual(e["kind"], "late_swap")


class LockedIn(unittest.TestCase):
    """Review, 1 Dec 2026: once his sub has kicked off and he hasn't, Sleeper has locked the pair.
    The entry says so; never the manual "Pickens already starts" or "his slot locks empty" text."""
    def shape(self, **over):
        return owner_shape(Etienne={"_ko": SUN, "locked": True}, Smith={"_ko": LATE},
                           McConkey={"_ko": MON}, **over)

    def test_the_pair_is_locked_in(self):
        players, starters = self.shape(bWR={"injury": {"status": "Out"}}, bTE={"on_ir": True})
        before, entries, final = plan(players, starters, first_lock=THU)
        e = next(e for e in entries if e["player_id"] == "Smith")
        self.assertEqual((e["kind"], e["locked_in"]), ("auto_sub", True))
        self.assertEqual(e["sub"]["player_id"], "Etienne")
        self.assertEqual(e["text"], "Locked if set: Etienne covers Smith. If not set, no bench sub is left.")
        for bad in ("swap in", "already starts", "locks empty", "set by", "Sleeper"):
            self.assertNotIn(bad, e["text"])
        self.assertEqual(ids(final), ids(before))
        self.assertEqual(e["auto_subs_used"], 1)
        # Nothing left to set, so no suggestion; the JSON round trip holds.
        cards = [{k: v for k, v in p.items() if k != "_ko"} for p in players]
        self.assertEqual(SG.week_late_swap({"players": cards, "late_swap": entries,
                                            "generated_at": "2026-12-06T18:30:00Z"}), [])
        self.assertEqual(json.loads(json.dumps(entries)), entries)

    def test_a_later_sub_is_offered_if_he_did_not_set_one(self):
        players, starters = self.shape()
        _, entries, _ = plan(players, starters, first_lock=THU)
        e = next(e for e in entries if e["player_id"] == "Smith")
        self.assertTrue(e["locked_in"])
        self.assertEqual(e["text"], f"Locked if set: Etienne covers Smith. If not set, auto-sub bWR by {model._when(LATE)}.")

    def test_a_better_live_sub_is_planned_as_usual(self):
        players, starters = self.shape(bWR={"exp_pts": 10.0, "healthy_pts": 10.0})
        _, entries, _ = plan(players, starters, first_lock=THU)
        e = next(e for e in entries if e["player_id"] == "Smith")
        self.assertFalse(e["locked_in"])
        self.assertEqual(e["sub"]["player_id"], "bWR")

    def test_a_locked_in_pair_uses_one_of_the_allowance(self):
        players, starters = self.shape(wr2={"injury": {"status": "Questionable"}, "_ko": LATE})
        _, entries, _ = plan(players, starters, first_lock=THU, settings={**ON, "max_subs": 1})
        e = next(e for e in entries if e["player_id"] == "wr2")
        self.assertEqual((e["kind"], e["auto_sub"]), ("late_swap", "none_left"))
        self.assertTrue(e["text"].endswith("; auto-subs used on Smith."), e["text"])

    def test_a_kicked_off_sub_is_locked_in_with_one_starter_only(self):
        players, starters = self.shape(wr2={"injury": {"status": "Questionable"}, "_ko": LATE})
        players = [p for p in players if p["id"] not in ("bWR", "bTE")]
        _, entries, _ = plan(players, starters, first_lock=THU, settings={**ON, "max_subs": 3})
        li = [e for e in entries if e.get("locked_in")]
        self.assertEqual([e["player_id"] for e in li], ["Smith"])        # the higher value
        w = next(e for e in entries if e["player_id"] == "wr2")
        self.assertEqual((w["kind"], w["auto_sub"]), ("late_swap", "none_eligible"))
        # No bench cover: said plainly, never "McConkey plays later but already starts".
        self.assertEqual(w["text"], f"Auto-sub a free agent for wr2 by {model._when(LATE)}. No bench player can cover him.")
        self.assertIsNone(w["later_starter"])
        # Out of auto-subs: no promise of one.
        _, entries, _ = plan(players, starters, first_lock=THU, settings={**ON, "max_subs": 1})
        w = next(e for e in entries if e["player_id"] == "wr2")
        self.assertEqual(w["auto_sub"], "none_eligible")
        self.assertEqual(w["text"], "Add a later free agent to late-swap for wr2. No bench player can cover him.")
        self.assertNotIn("already starts", w["text"])

    def test_locked_in_pairs_never_exceed_the_allowance(self):
        players, starters = self.shape(wr2={"injury": {"status": "Questionable"}, "_ko": LATE})
        players.append(pl("bRB2", "RB", 9.0, SUN, locked=True))
        _, entries, _ = plan(players, starters, first_lock=THU, settings={**ON, "max_subs": 1})
        self.assertEqual([e["player_id"] for e in entries if e.get("locked_in")], ["Smith"])
        self.assertTrue(all(e["auto_subs_used"] <= 1 for e in entries))

    def test_the_fallback_never_names_another_starter_s_sub(self):
        players, starters = self.shape(wr2={"injury": {"status": "Questionable"}, "_ko": LATE})
        _, entries, _ = plan(players, starters, first_lock=THU, settings={**ON, "max_subs": 3})
        w = next(e for e in entries if e["player_id"] == "wr2")
        self.assertEqual(w["sub"]["player_id"], "bWR")
        e = next(e for e in entries if e["player_id"] == "Smith")
        self.assertTrue(e["locked_in"])
        self.assertNotIn("bWR", e["text"])

    def test_never_with_the_game_time_rule(self):
        # The sub may not play first: a kicked-off sub could never have been his.
        players, starters = self.shape()
        _, entries, _ = plan(players, starters, first_lock=THU, settings={**ON, "sub_start_time_eligibility": 1})
        e = next(e for e in entries if e["player_id"] == "Smith")
        self.assertFalse(e.get("locked_in"))


class Joint(unittest.TestCase):
    """Review, 1 Dec 2026: subs are chosen together, so both starters are covered when both can be."""
    def test_both_covered(self):
        ps = [pl("qb", "QB", 20), pl("rbQ", "RB", 15, status="Questionable"), pl("wr1", "WR", 12),
              pl("wr2", "WR", 10), pl("te", "TE", 9), pl("wrQ", "WR", 16, status="Questionable"),
              pl("f2", "WR", 9), pl("k", "K", 8), pl("def", "DEF", 9), pl("bRB", "RB", 9), pl("bWR", "WR", 5)]
        before, entries, final = plan(ps, ["qb", "rbQ", "wr1", "wr2", "te", "wrQ", "f2", "k", "def"])
        sub = {e["player_id"]: e["sub"]["player_id"] for e in auto(entries)}
        self.assertEqual(sub, {"rbQ": "bRB", "wrQ": "bWR"})
        self.assertEqual([e for e in entries if e["kind"] == "late_swap"], [])
        self.assertEqual(ids(final), ids(before))
        slot_of = {pid: sl for sl, pid in final if pid}
        for e in auto(entries):
            self.assertEqual(slot_of[e["player_id"]], e["slot"])

    def test_his_value_if_he_plays_decides_who_gets_the_only_one(self):
        # Smith's chance of playing is low (exp 10.8) but he is worth 14 if he plays; wr2 is 12 either way.
        players, starters = owner_shape(Smith={"exp_pts": 10.8, "healthy_pts": 14.0},
                                        wr2={"exp_pts": 12.0, "healthy_pts": 12.0,
                                             "injury": {"status": "Questionable"}})
        _, entries, _ = plan(players, starters, settings={**ON, "max_subs": 1})
        self.assertEqual([e["player_id"] for e in auto(entries)], ["Smith"])

    def test_many_in_doubt_stays_fast(self):
        import time
        ps = [pl(f"s{i}", pos, 10 + i, status="Questionable") for i, pos in
              enumerate(["QB", "RB", "WR", "WR", "TE", "RB", "WR"])] + [pl("k", "K", 8), pl("def", "DEF", 7)]
        ps += [pl(f"b{i}", pos, 5 + i) for i, pos in enumerate(["RB", "WR", "TE", "WR", "RB", "QB"])]
        t = time.time()
        _, entries, _ = plan(ps, [p["id"] for p in ps[:9]], settings={**ON, "max_subs": 3})
        self.assertLess(time.time() - t, 5)
        self.assertEqual(len(auto(entries)), 3)


class Deadline(unittest.TestCase):
    def test_the_partner_kicking_off_first_sets_the_deadline(self):
        early = SUN - timedelta(hours=2)
        players, starters = owner_shape(McConkey={"_ko": early}, Etienne={"_ko": LATE})
        _, entries, _ = plan(players, starters)
        e = next(e for e in entries if e["player_id"] == "Smith")
        self.assertEqual(e["swap_with"]["player_id"], "McConkey")
        self.assertEqual(e["deadline_utc"], model.iso(early))
        self.assertIn(f"by {model._when(early)}.", e["text"])

    def test_a_sub_who_plays_first_sets_the_deadline_and_nothing_is_explained(self):
        # The pair locks at the sub's kickoff, before the starter's inactives: that is the deadline,
        # and the readers know why (owner, 1 Dec 2026: seasoned managers, not an article).
        players, starters = owner_shape(Etienne={"_ko": SUN}, Smith={"_ko": LATE}, McConkey={"_ko": MON})
        _, entries, _ = plan(players, starters)
        e = next(e for e in entries if e["player_id"] == "Smith")
        self.assertEqual(e["deadline_utc"], model.iso(SUN))
        self.assertEqual(e["text"], "Move Smith to FLEX, McConkey to WR; auto-sub Etienne by Sun 20:00.")
        for said in ("plays first", "locks", "inactives", "points count"):
            self.assertNotIn(said, e["text"])


class NoAutoSubs(unittest.TestCase):
    """A league without auto-subs: exactly today's manual plan (plus "kind")."""
    ROSTERS = [owner_shape(), owner_shape(wr2={"injury": {"status": "Questionable"}}),
               owner_shape(McConkey={"_ko": THU, "locked": True}, Etienne={"_ko": THU, "locked": True}),
               owner_shape(te={"injury": {"status": "Questionable"}}, bTE={"_ko": MON}),
               owner_shape(Etienne={"injury": {"status": "Questionable"}}, qb={"injury": {"status": "Day-To-Day"}})]

    def test_same_as_the_manual_planner(self):
        for settings in ({}, None, {"max_subs": 0}, {"max_subs": None, "sub_start_time_eligibility": 1}):
            for players, starters in self.ROSTERS:
                _, got, got_lu = plan(players, starters, settings=settings)
                _, want, want_lu = plan(players, starters, planner=model._late_swaps)
                self.assertTrue(want)
                self.assertEqual(got_lu, want_lu)
                self.assertTrue(all(e.pop("kind") == "late_swap" for e in got))
                self.assertEqual(got, want)


class AnyPosition(unittest.TestCase):
    """The manual plan (no auto-subs, or starters beyond the allowance) covers every position by the
    league's slot rules (audit 4 Dec 2026, P3): a QB, K or DEF in doubt gets a later bench player who
    fits his slot, and nobody is offered for a slot he can't start in."""
    OFF = {"max_subs": 0}

    def roster(self, **over):
        players, starters = owner_shape(**over)
        for p in players:
            if p["pos"] == "QB":
                p["matrix"] = True
        return players, starters

    def entry(self, players, starters, pid, settings=None):
        _, entries, final = plan(players, starters, settings=self.OFF if settings is None else settings)
        return next(e for e in entries if e["player_id"] == pid), final

    def test_qb_in_doubt_gets_a_later_bench_qb(self):
        players, starters = self.roster(qb={"injury": {"status": "Questionable"}})
        players.append(pl("qb2", "QB", 15, SNF, matrix=True))
        e, final = self.entry(players, starters, "qb")
        self.assertEqual(e["backup"]["player_id"], "qb2")
        self.assertEqual(e["backup"]["slot"], "QB")
        self.assertTrue(e["apply"])
        self.assertIn("swap in qb2", e["text"])
        self.assertIn(("QB", "qb"), final)

    def test_k_in_doubt_gets_a_later_bench_k(self):
        players, starters = self.roster(k={"injury": {"status": "Questionable"}})
        players.append(pl("k2", "K", 7.5, MON))
        e, _ = self.entry(players, starters, "k")
        self.assertEqual((e["backup"]["player_id"], e["backup"]["slot"]), ("k2", "K"))

    def test_def_in_doubt_gets_a_later_bench_def(self):
        players, starters = self.roster(**{"def": {"injury": {"status": "Questionable"}}})
        players.append(pl("def2", "DEF", 6.0, SNF))
        e, _ = self.entry(players, starters, "def")
        self.assertEqual((e["backup"]["player_id"], e["backup"]["slot"]), ("def2", "DEF"))

    def test_earlier_bench_qb_is_no_backup(self):
        players, starters = self.roster(qb={"injury": {"status": "Questionable"}, "_ko": LATE})
        players.append(pl("qb2", "QB", 15, SUN, matrix=True))
        e, _ = self.entry(players, starters, "qb")
        self.assertIsNone(e["backup"])
        self.assertEqual(e["no_cover"], "no later bench cover")

    def test_flex_still_works(self):
        players, starters = self.roster(Smith={"_ko": SUN})
        e, final = self.entry(players, starters, "Smith")
        # Smith moves to FLEX so the later RB can come in for him; McConkey takes his WR slot.
        self.assertEqual((e["backup"]["player_id"], e["backup"]["slot"]), ("Etienne", "FLEX"))
        self.assertEqual(e["backup"]["cost_pts"], 0.0)
        self.assertEqual(ids(final), sorted(starters))

    def test_qb_never_covers_a_wr_slot(self):
        players, starters = self.roster()
        players = [p for p in players if p["id"] not in ("Etienne", "bWR", "bTE")]
        players.append(pl("qb2", "QB", 25, MON, matrix=True))
        for settings in (self.OFF, {"max_subs": 2}):
            _, entries, _ = plan(players, starters, settings=settings)
            e = next(e for e in entries if e["player_id"] == "Smith")
            self.assertNotEqual((e.get("backup") or {}).get("player_id"), "qb2")
            self.assertNotEqual((e.get("sub") or {}).get("player_id"), "qb2")

    def test_beyond_the_allowance(self):
        # One auto-sub a week goes to the more valuable WR; the QB in doubt gets the manual plan.
        players, starters = self.roster(qb={"injury": {"status": "Questionable"}, "p_play": 0.85, "exp_pts": 12, "healthy_pts": 12})
        players.append(pl("qb2", "QB", 11, SNF, matrix=True))
        _, entries, _ = plan(players, starters, settings={"max_subs": 1})
        subs = [e["player_id"] for e in entries if e["kind"] == "auto_sub"]
        late = next(e for e in entries if e["kind"] == "late_swap" and e["player_id"] == "qb")
        self.assertEqual(subs, ["Smith"])
        self.assertEqual(late["backup"]["player_id"], "qb2")

    def test_bench_qb_close_call_against_the_starting_qb(self):
        # The weakest starter he could replace is the QB, not a lower-scoring TE.
        players, starters = self.roster()
        players.append(pl("qb2", "QB", 18, SUN, status="Questionable", matrix=True))
        players.append(pl("qb3", "QB", 12, MON, matrix=True))
        e, _ = self.entry(players, starters, "qb2")
        self.assertFalse(e["in_suggested_lineup"])
        self.assertIn("vs 20.0 for your weakest starter", e["text"])
        self.assertEqual((e["backup"]["player_id"], e["backup"]["slot"]), ("qb3", "QB"))

    def test_cost_counts_every_position(self):
        # A bench K in doubt whose only later cover is the starting K: holding him out costs the
        # K points the lineup gives up (8.0 - 7.5), not 0 because K isn't RB/WR/TE.
        players, starters = self.roster(k={"_ko": SNF})
        players.append(pl("k2", "K", 7.5, SUN, status="Questionable"))
        e, _ = self.entry(players, starters, "k2")
        self.assertIsNone(e["backup"])
        self.assertEqual(e["later_starter"]["player_id"], "k")
        self.assertAlmostEqual(e["later_starter"]["cost_pts"], 0.5)

    def test_bench_wr_close_call_ignores_the_te_slot(self):
        # A WR can't take the TE's slot: his weakest starter is a WR or FLEX one (10.5), not the TE (9).
        players, starters = self.roster()
        players.append(pl("wr9", "WR", 9.5, SUN, status="Questionable"))
        e, _ = self.entry(players, starters, "wr9")
        self.assertIn("vs 10.5 for your weakest starter", e["text"])


class Suggestion(unittest.TestCase):
    def board(self, **over):
        players, starters = owner_shape(**over)
        _, entries, _ = plan(players, starters)
        cards = [{k: v for k, v in p.items() if k != "_ko"} for p in players]
        return {"players": cards, "late_swap": entries, "generated_at": "2026-12-01T16:50:00Z"}

    def test_text_and_why(self):
        b = self.board()
        out = SG.week_late_swap(b)
        e = auto(b["late_swap"])[0]
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["text"], "Auto-sub Etienne for Smith")
        self.assertEqual(out[0]["why"], e["text"])
        self.assertEqual(out[0]["priority"], 1)

    def test_nothing_once_he_or_his_sub_has_kicked_off(self):
        b = self.board()
        b["generated_at"] = "2026-12-06T18:30:00Z"          # Smith's game is under way
        self.assertEqual(SG.week_late_swap(b), [])
        b = self.board()
        for p in b["players"]:
            if p["id"] == "Etienne":
                p["locked"] = True
        self.assertEqual(SG.week_late_swap(b), [])


class OnTheBoard(unittest.TestCase):
    """build_board on the fixture league with auto-subs on: entries carry "kind", and the lineup's
    players and total are the same as with them off."""
    @classmethod
    def setUpClass(cls):
        import fixtures

        def build(settings):
            inp = fixtures.inputs()
            inp.league["settings"] = {**inp.league["settings"], **settings}
            inp.sleeper_players["6"].update(injury_status="Questionable", injury_body_part="Hamstring")
            return model.build_board(inp)
        cls.on, cls.off = build({"max_subs": 2}), build({})

    def test_kinds(self):
        self.assertTrue(self.off["late_swap"])
        self.assertTrue(all(e["kind"] == "late_swap" for e in self.off["late_swap"]))
        self.assertTrue(all(e["kind"] in ("late_swap", "auto_sub") for e in self.on["late_swap"]))

    def test_same_players_and_total(self):
        def view(b):
            P = {p["id"]: p for p in b["players"]}
            pids = sorted(r["player_id"] for r in b["lineup"] if r["player_id"])
            return pids, round(sum(P[x]["exp_pts"] or 0 for x in pids), 6)
        on = [e for e in self.on["late_swap"] if e["kind"] == "auto_sub"]
        self.assertEqual([e["player_id"] for e in on], ["6"])     # the questionable WR gets one
        self.assertEqual(view(self.on), view(self.off))
        slot_of = {r["player_id"]: r["slot"] for r in self.on["lineup"] if r["player_id"]}
        for e in on:
            self.assertEqual(slot_of[e["player_id"]], e["slot"])
            self.assertNotIn(e["sub"]["player_id"], slot_of)
        self.assertEqual(json.loads(json.dumps(self.on["late_swap"])), self.on["late_swap"])
        names = [s["text"] for s in self.on["suggestions"]["week"]]
        self.assertIn("Auto-sub Hotel for Foxtrot by Sun 19:00", names)   # the card's decision is the title
        self.assertFalse(any("is your late swap" in t for t in names), names)


class CloseCallDoesNotRepeatAnAutoSub(unittest.TestCase):
    """A starter and the bench player set as his auto-sub are one piece of advice: the close call
    for that same pair is dropped (it asked for a news check that can come after the pair locks)."""

    def setUp(self):
        import suggestions as SG
        import test_suggestions as TS
        self.SG, self.b = SG, TS.board()
        calls = SG.week_close_calls(self.b)
        self.assertEqual(len(calls), 1, "the fixture board has one close call")
        self.starter, self.bench = calls[0]["players"]

    def test_the_pair_with_an_auto_sub_is_not_a_close_call(self):
        self.b["late_swap"] = [{"kind": "auto_sub", "player_id": self.starter, "sub": {"player_id": self.bench}}]
        self.assertEqual(self.SG.week_close_calls(self.b), [])

    def test_another_pair_or_a_manual_swap_keeps_the_close_call(self):
        for entry in ({"kind": "auto_sub", "player_id": self.starter, "sub": {"player_id": "someone-else"}},
                      {"kind": "late_swap", "player_id": self.starter, "backup": {"player_id": self.bench}},
                      {"kind": "auto_sub", "player_id": "another-starter", "sub": {"player_id": self.bench}}):
            self.b["late_swap"] = [entry]
            self.assertEqual(len(self.SG.week_close_calls(self.b)), 1, entry)



# ---------------------------------------------------------------------------
# The words: for seasoned fantasy managers (owner, 1 Dec 2026)
# ---------------------------------------------------------------------------
import re  # noqa: E402

CAP = 140
# How auto-subs, late swap and Sleeper work is never explained.
EXPLAINS = re.compile(r"Sleeper|mobile app|locks at|pair locks|locked in since|puts \w+ in|for you\b|points count|"
                      r"inactives are out|list out|locks empty|slot stays empty|in doubt himself|plays later but|"
                      r"projected points|so he stays in|If he's inactive|If \w+ is inactive", re.I)


def sentences(text):
    """Full stops, question and exclamation marks that end a sentence (not the one in 9.6, nor the one in a name: "St. Brown")."""
    return len(re.findall(r"(?<!\bSt)(?<!\bJr)(?<!\bSr)[.!?](?=\s|$)", text))


def within_cap(test, text):
    test.assertLessEqual(len(text), CAP, text)
    test.assertLessEqual(sentences(text), 2, text)
    test.assertTrue(text.endswith("."), text)
    test.assertIsNone(EXPLAINS.search(text), text)
    test.assertNotIn("SAST", text)                                  # day and time; the page is in SAST throughout
    test.assertNotRegex(text, r"\d\d (Jan|Feb|Mar|Sep|Oct|Nov|Dec) ", text)


REAL = {"Smith": "DeVonta Smith", "Etienne": "Travis Etienne Jr.", "McConkey": "Ladd McConkey", "wr2": "George Pickens",
        "bWR": "Tyler Warren", "bTE": "Hunter Henry", "qb": "Jayden Daniels", "te": "Brock Bowers", "rb1": "Kyren Williams",
        "rb2": "Chase Brown", "k": "Chris Boswell", "def": "Denver Broncos"}
LONG = {"Smith": "Nick Westbrook-Ikhine", "Etienne": "Equanimeous St. Brown", "McConkey": "Jaxon Smith-Njigba",
        "wr2": "Marvin Harrison Jr.", "bWR": "Marquez Valdes-Scantling", "bTE": "Harold Fannin Jr.", "qb": "DJ Uiagalelei"}


# Two pairs who share a surname (and one with full stops in his first name), starters and bench.
TWINS = {"Smith": "Parker Washington", "Etienne": "Malik Washington", "McConkey": "A.J. Brown", "rb2": "Chase Brown",
         "wr2": "Marvin Harrison Jr.", "bWR": "Marquez Valdes-Scantling", "bTE": "Harold Fannin Jr."}


def named(names=REAL, **over):
    """The owner's shape with real-looking names, and Smith 72% to play (14.0 healthy)."""
    over = {k: dict(v) for k, v in over.items()}
    over["Smith"] = {"p_play": 0.72, **over.get("Smith", {})}
    players, starters = owner_shape(**over)
    for p in players:
        p["name"] = names.get(p["id"], REAL.get(p["id"], p["id"]))
    return players, starters


def text_of(entries, pid):
    return next(e for e in entries if e["player_id"] == pid)["text"]


class Words(unittest.TestCase):
    """Every text rule 5 can write: one action, then the numbers behind it (the starter's chance of
    playing and value if he plays, the sub's number, the deadline as day and time). At most two
    sentences and 140 characters; nothing about how Sleeper works."""

    def test_the_owner_s_card(self):
        # Before: "Set Travis Etienne Jr. (8.0) as DeVonta Smith's auto-sub. If Smith is inactive, Sleeper
        # puts Etienne in for you. Set it in the Sleeper mobile app before Sun 06 Dec 20:00 SAST. Etienne
        # plays first, so the pair locks at his kickoff, before Smith's inactives are out (...)".
        players, starters = named(Etienne={"pos": "WR", "exp_pts": 8.0, "healthy_pts": 8.0, "_ko": SUN}, bWR={"exp_pts": 5.0},
                                  Smith={"_ko": LATE, "p_play": 0.72, "healthy_pts": 12.1, "exp_pts": 8.7})
        _, entries, _ = plan(players, starters)
        self.assertEqual(text_of(entries, "Smith"), "Auto-sub Etienne for Smith by Sun 20:00.")

    def test_a_slot_trade(self):
        _, entries, _ = plan(*named())
        t = text_of(entries, "Smith")
        self.assertEqual(t, "Move Smith to FLEX, McConkey to WR; auto-sub Etienne by Sun 20:00.")
        within_cap(self, t)

    def test_a_sub_in_doubt(self):
        players, starters = named(Etienne={"injury": {"status": "Questionable"}})
        players = [p for p in players if p["id"] not in ("bWR", "bTE")]
        _, entries, _ = plan(players, starters)
        t = text_of(entries, "Smith")
        self.assertEqual(t, "Move Smith to FLEX, McConkey to WR; auto-sub Etienne (Questionable) by Sun 20:00. No sound sub fits.")     # 136: the shorter lead leaves room for "McConkey to WR"
        within_cap(self, t)

    def test_nobody_on_the_bench_can_cover(self):
        players, starters = named()
        players = [p for p in players if p["id"] not in ("Etienne", "bWR", "bTE")]
        _, entries, _ = plan(players, starters)
        t = text_of(entries, "Smith")
        # The action first (review, 2 Dec 2026), then his numbers, then why.
        self.assertEqual(t, "Auto-sub a free agent for Smith by Sun 20:00. No bench player can cover him.")
        within_cap(self, t)
        # The suggestion's title says the same words as its why (entry "no_cover"), never "no later
        # backup on your bench" over a why that says nobody fits (review, 2 Dec 2026).
        import suggestions as SG
        e = next(x for x in entries if x["name"].split()[-1] == "Smith" and x.get("in_suggested_lineup"))
        self.assertEqual(e["no_cover"], "no bench player can cover him")
        listed = {"id": e["player_id"], "name": e["name"], "injury": {"status": "Questionable"}}
        said = SG.week_late_swap({"players": [listed], "late_swap": [{**e, "kickoff_utc": None}]})[0]
        self.assertEqual(said["text"], "Questionable Smith: no bench player can cover him")
        # In doubt on his chance alone (status.in_doubt, no listing): never called Questionable.
        unlisted = {**listed, "injury": {"status": None}, "p_play": 0.92}
        said = SG.week_late_swap({"players": [unlisted], "late_swap": [{**e, "kickoff_utc": None}]})[0]
        self.assertEqual(said["text"], "Smith in doubt: no bench player can cover him")
        self.assertIn(e["no_cover"], said["why"].lower())
        self.assertEqual(SG.week_late_swap({"players": [{"id": e["player_id"], "name": e["name"], "p_basis": "hurt", "p_play": 0.46,
                                                         "injury": {"status": "Out"}}],
                                            "late_swap": [{**e, "kickoff_utc": None}]})[0]["text"],
                         "Smith in doubt: no bench player can cover him")
        # The league's game-time rule: the reason says a sub would have to play first.
        players, starters = named(Etienne={"_ko": THU + timedelta(hours=1)})
        players = [p for p in players if p["id"] not in ("bWR", "bTE")]
        _, entries, _ = plan(players, starters, settings={**ON, "sub_start_time_eligibility": 1})
        t = text_of(entries, "Smith")
        # The swap's cost comes before the odds: the cap drops the reason, never the cost.
        self.assertEqual(t, "Late-swap McConkey (10.5, Sun 23:25) for Smith at WR. Benching McConkey costs 0.9; "
                            "Smith 72% to play, 14.0 healthy.")
        within_cap(self, t)
        players = [p for p in players if p["id"] != "Etienne"]
        _, entries, _ = plan(players, starters, settings={**ON, "sub_start_time_eligibility": 1})
        t = text_of(entries, "Smith")
        self.assertEqual(t, "Auto-sub a free agent for Smith by Sun 20:00. "
                            "No bench player can cover him without playing first.")
        within_cap(self, t)

    def test_the_only_sub_covers_another_starter(self):
        players, starters = named(wr2={"injury": {"status": "Questionable"}, "p_play": 0.85})
        players = [p for p in players if p["id"] not in ("Etienne", "bTE")]
        _, entries, _ = plan(players, starters)
        t = text_of(entries, "wr2")            # Smith (14.0 if he plays) gets the one sub
        self.assertEqual(t, "Auto-sub a free agent for Pickens by Sun 20:00. Warren covers Smith.")
        within_cap(self, t)

    def test_a_pair_already_locked_in(self):
        players, starters = named(Etienne={"_ko": SUN, "locked": True}, Smith={"_ko": LATE}, McConkey={"_ko": MON})
        _, entries, _ = plan(players, starters, first_lock=THU)
        t = text_of(entries, "Smith")
        self.assertEqual(t, "Locked if set: Etienne covers Smith. If not set, auto-sub Warren by Sun 23:25.")
        within_cap(self, t)
        players = [p for p in players if p["id"] not in ("bWR", "bTE")]
        _, entries, _ = plan(players, starters, first_lock=THU)
        t = text_of(entries, "Smith")
        self.assertEqual(t, "Locked if set: Etienne covers Smith. If not set, no bench sub is left.")
        within_cap(self, t)

    def test_beyond_the_allowance(self):
        players, starters = named(wr2={"injury": {"status": "Questionable"}, "p_play": 0.85})
        _, entries, _ = plan(players, starters, settings={**ON, "max_subs": 1})
        t = text_of(entries, "wr2")            # the one auto-sub goes to Smith
        self.assertEqual(t, "Late-swap Warren (6.0, Tue 03:00) for Pickens at WR. Pickens 85% to play, 13.0 healthy; auto-subs used on Smith.")
        within_cap(self, t)
        # A bench receiver who could be his auto-sub, but plays before him: no late swap either.
        players, starters = named(wr2={"injury": {"status": "Questionable"}, "p_play": 0.85}, bWR={"_ko": THU + timedelta(hours=40)})
        players = [p for p in players if p["id"] != "bTE"]
        _, entries, _ = plan(players, starters, settings={**ON, "max_subs": 1})
        e = next(e for e in entries if e["player_id"] == "wr2")
        self.assertEqual((e["auto_sub"], e["backup"]), ("none_left", None))
        self.assertEqual(e["text"], "Add a later free agent to late-swap for Pickens. Auto-subs used on Smith.")
        within_cap(self, e["text"])
        # Nobody fits him at all, and no auto-sub is left for a free agent.
        players = [p for p in players if p["id"] != "bWR"]
        _, entries, _ = plan(players, starters, settings={**ON, "max_subs": 1})
        t = text_of(entries, "wr2")
        self.assertEqual(t, "Add a later free agent to late-swap for Pickens. No bench player can cover him.")
        within_cap(self, t)

    def test_beyond_the_allowance_a_benched_backup_and_a_starter_the_manual_plan_brought_in(self):
        # One auto-sub (Smith's). Pickens' late swap benches a starter to hold him (Brown, 0.5 cheaper
        # than the next man): the words say whom. McConkey, questionable on the bench, takes Brown's
        # place: he was never weighed for an auto-sub, so his words are the manual plan's own.
        q = {"injury": {"status": "Questionable"}, "p_play": 0.85}   # Smith (72%) has more at stake
        players, starters = named(Etienne={"exp_pts": 12.0}, McConkey=q, wr2={**q, "_ko": SUN}, bTE={"_ko": LATE})
        lineup, entries, final = plan(players, starters, settings={**ON, "max_subs": 1})
        self.assertNotIn("McConkey", ids(lineup))
        self.assertIn("McConkey", ids(final))
        self.assertNotIn("rb2", ids(final))
        p = next(e for e in entries if e["player_id"] == "wr2")
        self.assertEqual((p["auto_sub"], p["apply"], p["backup"]["player_id"]), ("none_left", True, "rb2"))
        self.assertEqual(p["text"], "Late-swap Brown (11.0, Sun 20:00) for Pickens at FLEX. "
                                    "Benching Brown costs 0.5; Pickens 85% to play, 13.0 healthy; auto-subs used on Smith.")
        m = next(e for e in entries if e["player_id"] == "McConkey")
        self.assertTrue(m["in_suggested_lineup"])
        self.assertNotIn("auto_sub", m)
        # Henry plays later, but only in a lineup 12.0 worse: not adopted, so not named (review, 2 Dec 2026).
        self.assertIsNone(m["backup"])
        self.assertEqual(m["text"], "Add a later free agent to late-swap for McConkey. No bench player can cover him.")
        self.assertNotIn("uto-sub fits", m["text"])                     # nobody checked: never claimed
        self.assertNotIn("bench sub fits", m["text"])
        for e in entries:
            within_cap(self, e["text"])

    # ---- leagues without auto-subs: the manual late-swap plan ----------------------------------
    def manual(self, players, starters):
        return plan(players, starters, settings={})[1]

    def test_manual_swap(self):
        t = text_of(self.manual(*named()), "Smith")
        self.assertEqual(t, "Start Smith at FLEX. If he sits, swap in Etienne (9.6, Sun 23:25); Smith 72% to play, 14.0 healthy.")
        within_cap(self, t)

    def test_manual_swap_that_benches_a_starter_says_what_it_costs(self):
        # The only later player starts (10.0); a bench player worth nearly as much plays early (9.5).
        ea = SUN - timedelta(hours=3)
        players = [pl("qb", "QB", 20, ea), pl("rb1", "RB", 14, ea), pl("Smith", "WR", 13, SUN, "Questionable", p_play=0.72),
                   pl("wr2", "WR", 12, ea), pl("te", "TE", 9, ea), pl("rb2", "RB", 11, ea), pl("McConkey", "WR", 10, MON),
                   pl("k", "K", 8, ea), pl("def", "DEF", 7, ea), pl("bEarly", "WR", 9.5, ea)]
        e = next(e for e in self.manual(players, ["qb", "rb1", "Smith", "wr2", "te", "rb2", "McConkey", "k", "def"])
                 if e["player_id"] == "Smith")
        self.assertTrue(e["apply"])
        self.assertEqual(e["text"], "Start Smith at WR. If he sits, swap in McConkey (10.0, Tue 03:00); benching McConkey costs 0.5; "
                                    "Smith 72% to play, 13.0 healthy.")
        within_cap(self, e["text"])

    def test_manual_no_backup_the_later_player_already_starts(self):
        players, starters = named()
        players = [p for p in players if p["id"] not in ("Etienne", "bWR", "bTE")]
        e = next(e for e in self.manual(players, starters) if e["player_id"] == "Smith")
        self.assertEqual((e["later_starter"]["name"], e["later_starter"]["cost_pts"]), ("Brock Bowers", 9.0))
        self.assertEqual(e["text"], "Start or sit Smith by Sun 20:00: no later bench cover. "
                                    "Smith 72% to play, 14.0 healthy; holding Bowers out costs 9.0.")
        within_cap(self, e["text"])

    def test_manual_no_backup_at_all(self):
        players, starters = named(Smith={"_ko": MON})              # nobody plays after him
        players = [p for p in players if p["id"] not in ("Etienne", "bWR", "bTE")]
        t = text_of(self.manual(players, starters), "Smith")
        # What to decide, and by when (review, 2 Dec 2026: "Decide by Sun 20:00" did not say what).
        self.assertEqual(t, "Start or sit Smith by Sun 20:00: no later bench cover. Smith 72% to play, 14.0 healthy.")
        within_cap(self, t)

    def test_manual_the_later_bench_player_covers_someone_else(self):
        # Three questionable receivers, one later bench player: he covers one of them.
        ea = SUN - timedelta(hours=3)
        players = [pl("qb", "QB", 20, ea), pl("rb1", "RB", 14, ea), pl("Smith", "WR", 13, SUN, "Questionable", p_play=0.72),
                   pl("Pickens", "WR", 12, SUN, "Questionable"), pl("te", "TE", 9, ea), pl("McConkey", "WR", 11, SUN, "Questionable"),
                   pl("rb2", "RB", 10, ea), pl("k", "K", 8, ea), pl("def", "DEF", 7, ea), pl("Warren", "WR", 6, MON)]
        entries = self.manual(players, ["qb", "rb1", "Smith", "Pickens", "te", "McConkey", "rb2", "k", "def"])
        covered = next(e for e in entries if e["backup"])
        left = [e["text"] for e in entries if not e["backup"]]
        self.assertEqual(len(left), 2)
        self.assertIn("swap in Warren (6.0, Tue 03:00)", covered["text"])
        for t in left:
            self.assertRegex(t, rf"^Start or sit \w+ by Sun 17:00: no late swap left\. \w+ .*healthy; Warren covers {covered['name']}\.$")
        for e in entries:
            within_cap(self, e["text"])

    def test_manual_bench_close_call(self):
        # A questionable tight end on the bench, close to the weakest starter (the TE, 9.0).
        players, starters = named(bTE={"exp_pts": 6.0, "healthy_pts": 8.5, "p_play": 0.7, "injury": {"status": "Questionable"}},
                                  Smith={"injury": {"status": None}, "p_play": 1.0})
        entries = self.manual(players, starters)
        e = next(e for e in entries if e["player_id"] == "bTE")
        self.assertFalse(e["in_suggested_lineup"])
        self.assertRegex(e["text"], r"^Close call: Henry 8\.5 healthy vs \d+\.\d for your weakest starter\. ")
        self.assertIn("if he sits", e["text"]) if e["backup"] else self.assertIn("if you start him", e["text"])
        within_cap(self, e["text"])
        # ... and with no later cover at all.
        players, starters = named(bTE={"exp_pts": 6.0, "healthy_pts": 8.5, "injury": {"status": "Questionable"}, "_ko": MON},
                                  Smith={"injury": {"status": None}, "p_play": 1.0}, bWR={"_ko": SUN}, McConkey={"_ko": SUN}, Etienne={"_ko": SUN})
        e = next(e for e in self.manual(players, starters) if e["player_id"] == "bTE")
        self.assertEqual(e["text"], "Close call: Henry 8.5 healthy vs 9.0 for your weakest starter. "
                                    "No later bench cover if you start him.")
        within_cap(self, e["text"])

    def test_a_long_name_bench_close_call_keeps_the_swap(self):
        # With two long names the comparison with the weakest starter gives way, never the man to swap in.
        names = {**REAL, "bWR": "Marquez Valdes-Scantling", "Etienne": "Jaxon Smith-Njigba"}
        over = dict(Smith={"injury": {"status": None}, "p_play": 1.0},
                    bWR={"injury": {"status": "Questionable"}, "exp_pts": 8.0, "healthy_pts": 12.0, "_ko": SUN})
        for entries in (self.manual(*named(names, **over)), plan(*named(names, **over))[1]):
            e = next(e for e in entries if e["player_id"] == "bWR")
            self.assertEqual((e["in_suggested_lineup"], e["backup"]["name"]), (False, "Jaxon Smith-Njigba"))
            self.assertEqual(e["text"], "Close call: Valdes-Scantling 12.0 healthy. "
                                        "If started at FLEX, swap in Smith-Njigba (9.6, Sun 23:25) if he sits.")
            within_cap(self, e["text"])

    # ---- every variant, long names too -----------------------------------------------------------
    def rosters(self, names):
        q = {"injury": {"status": "Questionable"}}
        hp = {"injury": {"status": "Out"}, "p_basis": "hurt", "p_play": 0.46}
        shapes = [
            {}, {"wr2": q}, {"wr2": q, "qb": q, "te": q}, {"Etienne": q}, {"Etienne": q, "bWR": q, "bTE": q},
            {"Etienne": {"_ko": SUN, "locked": True}, "Smith": {"_ko": LATE}, "McConkey": {"_ko": MON}},
            {"Etienne": {"_ko": SUN, "locked": True}, "Smith": {"_ko": LATE}, "McConkey": {"_ko": MON}, "wr2": {**q, "_ko": LATE}},
            {"McConkey": {"_ko": THU, "locked": True}, "Etienne": {"_ko": THU, "locked": True}},
            {"Etienne": {"_ko": THU + timedelta(hours=1)}}, {"bTE": {**q, "healthy_pts": 8.9}, "wr2": q},
            {"McConkey": {"_ko": SUN}, "Etienne": {"_ko": SUN}, "bWR": {"_ko": SUN}, "wr2": q},
            {"Etienne": {"_ko": THU + timedelta(hours=40), "exp_pts": 10.0}, "bWR": {"exp_pts": 0.0}, "bTE": {"on_ir": True}},
            {"Smith": {"injury": {"status": "Day-To-Day"}}, "qb": {"injury": {"status": "Day-To-Day"}}},
            {"Smith": {"injury": {"status": None}}, "bTE": {**q, "exp_pts": 6.0, "healthy_pts": 8.5}},
            {"Smith": {"injury": {"status": None}}, "Etienne": {**q, "exp_pts": 7.0, "healthy_pts": 10.0, "_ko": SUN}},
            # Hurt in the game just played, not ruled on yet (model.hurt_pending): listed Out, in doubt.
            # As the starter, as a second starter, and as the only sub left (his chance beside his number).
            {"Smith": hp}, {"wr2": {**hp, "exp_pts": 6.0}, "qb": hp},
            {"Etienne": {**hp, "exp_pts": 4.4}, "bWR": {"on_ir": True}, "bTE": {"on_ir": True}},
        ]
        for over in shapes:
            for drop in ((), ("bWR", "bTE"), ("Etienne",), ("Etienne", "bWR", "bTE")):
                players, starters = named(names, **over)
                yield [p for p in players if p["id"] not in drop], starters

    def test_every_variant_is_within_the_cap(self):
        seen, n, odd = set(), 0, 0
        for names in (REAL, LONG, TWINS):
            for settings in (ON, {**ON, "max_subs": 1}, {**ON, "sub_start_time_eligibility": 1}, {**ON, "max_subs": 3}, {}):
                for players, starters in self.rosters(names):
                    _, entries, _ = plan(players, starters, settings=settings)
                    for e in entries:
                        n += 1
                        within_cap(self, e["text"])
                        # Long names give up numbers, never the action: the sub or backup is always named,
                        # and so is the starter he is for.
                        nm = model._names(players)
                        who = (e.get("sub") or e.get("backup") or {}).get("name")
                        if who:
                            self.assertIn(nm(who), e["text"], e["text"])
                        self.assertIn(nm(e["name"]), e["text"], e["text"])
                        seen.add((e["kind"], bool(e.get("locked_in")), e.get("auto_sub"), bool(e.get("from_slot")),
                                  bool((e.get("sub") or {}).get("in_doubt")), bool(e.get("backup")),
                                  bool(e.get("later_starter")), e["in_suggested_lineup"]))
                    cards = [{k: v for k, v in p.items() if k != "_ko"} for p in players]
                    for x in SG.week_late_swap({"players": cards, "late_swap": entries, "generated_at": "2026-12-01T16:50:00Z"}):
                        self.assertLessEqual(len(x["text"].split()), SG.MAX_WORDS, x["text"])
                        self.assertIsNone(EXPLAINS.search(x["text"] + " " + x["why"]), x)
                        self.assertLessEqual(len(x["why"]), CAP, x["why"])      # an unknown listing included
                        self.assertLessEqual(sentences(x["why"]), 2, x["why"])
                        odd += x["why"].lower().count("listed 'day-to-day'")
        self.assertGreater(n, 900)
        self.assertGreater(odd, 20)                                     # the unknown listing was among them
        kinds = {k[0] for k in seen}
        self.assertEqual(kinds, {"auto_sub", "late_swap"})
        for want, where in (((lambda k: k[0] == "auto_sub" and k[1]), "locked in"),
                            ((lambda k: k[0] == "auto_sub" and k[3]), "a slot trade"),
                            ((lambda k: k[0] == "auto_sub" and not k[3] and not k[1]), "no move"),
                            ((lambda k: k[0] == "auto_sub" and k[4]), "a sub in doubt"),
                            ((lambda k: k[2] == "none_left" and k[5]), "beyond the allowance, a late swap"),
                            ((lambda k: k[2] == "none_left" and not k[5]), "beyond the allowance, no cover"),
                            ((lambda k: k[2] == "none_eligible" and not k[5]), "nobody can cover"),
                            ((lambda k: k[2] == "none_eligible" and k[5]), "no auto-sub, a late swap"),
                            ((lambda k: k[0] == "late_swap" and k[2] is None and k[5] and k[7]), "manual swap"),
                            ((lambda k: k[0] == "late_swap" and k[2] is None and k[6] and k[7]), "manual, later starter"),
                            ((lambda k: k[0] == "late_swap" and k[2] is None and not k[5] and not k[6] and k[7]), "manual, no backup"),
                            ((lambda k: k[0] == "late_swap" and not k[7] and k[5]), "bench close call with a swap"),
                            ((lambda k: k[0] == "late_swap" and not k[7] and not k[5]), "bench close call, no cover")):
            self.assertTrue(any(want(k) for k in seen), f"no roster produced: {where}")

    def test_long_names_drop_the_last_numbers_never_the_decision(self):
        say = model._say
        self.assertEqual(say("Do it", "one; two"), "Do it. One; two.")
        self.assertEqual(say("Do it", model._Named("bWR covers Q1"), "decide by Sun"), "Do it. bWR covers Q1; decide by Sun.")
        long_lead, short_lead = "L" * 100, "S" * 60
        a, b = "a" * 30, "b" * 30
        self.assertEqual(say([long_lead, short_lead], a, b), f"{short_lead}. A{a[1:]}; {b}.")     # the shorter lead keeps both numbers
        self.assertEqual(say([long_lead], a, b), f"{long_lead}. A{a[1:]}.")                       # then the last number goes
        self.assertEqual(say(["L" * 139]), "L" * 139 + ".")
        self.assertEqual(len(say(["L" * 300], a)), CAP)                                           # never over, whatever the names
        self.assertEqual(say("Do it", None, a), f"Do it. A{a[1:]}.")
        # One more number only when nothing else was given up for it.
        self.assertEqual(say("Do it", a, extra="it costs 1.0"), f"Do it. A{a[1:]}; it costs 1.0.")
        self.assertEqual(say("Do it", extra="it costs 1.0"), "Do it. It costs 1.0.")
        self.assertEqual(say([long_lead, short_lead], a, b, extra="it costs 1.0"), f"{short_lead}. A{a[1:]}; {b}.")
        self.assertEqual(say("L" * 95, a, extra="it costs 1.0"), "L" * 95 + f". A{a[1:]}.")

    def test_day_and_time(self):
        self.assertEqual(model._when(SUN), "Sun 20:00")                                           # 18:00 UTC, in SAST
        self.assertEqual(model._when(MON), "Tue 03:00")

    def test_the_numbers_behind_a_starter(self):
        q = {"name": "DeVonta Smith", "p_play": 0.72, "healthy_pts": 12.1, "exp_pts": 8.7, "injury": {"status": "Questionable"}}
        self.assertEqual(model._odds(q), "Smith 72% to play, 12.1 healthy")
        self.assertEqual(model._odds(q, named=False), "72% to play, 12.1 healthy")
        self.assertEqual(model._odds({**q, "p_play": None}), "Smith 12.1 healthy")
        self.assertEqual(model._odds({**q, "p_play": 1.0}), "Smith 12.1 healthy")
        self.assertEqual(model._odds({**q, "p_play": None, "healthy_pts": None, "exp_pts": None}), "Smith listed Questionable")

    def test_the_suggestion(self):
        players, starters = named()
        _, entries, _ = plan(players, starters)
        cards = [{k: v for k, v in p.items() if k != "_ko"} for p in players]
        out = SG.week_late_swap({"players": cards, "late_swap": entries, "generated_at": "2026-12-01T16:50:00Z"})
        self.assertEqual([(x["text"], x["why"]) for x in out],
                         [("Auto-sub Etienne for Smith", "Move Smith to FLEX, McConkey to WR; auto-sub Etienne by Sun 20:00.")])
        # The manual plan: the title as it was, the why the card's own words (the action, then his
        # chance and value; it was a line of kickoff times with neither, review 2 Dec 2026).
        entries = self.manual(players, starters)
        out = SG.week_late_swap({"players": cards, "late_swap": entries, "generated_at": "2026-12-01T16:50:00Z"})
        self.assertEqual([(x["text"], x["why"]) for x in out],
                         [("Questionable Smith: Etienne is your late swap",
                           "Start Smith at FLEX. If he sits, swap in Etienne (9.6, Sun 23:25); Smith 72% to play, 14.0 healthy.")])
        self.assertEqual(out[0]["why"], text_of(entries, "Smith"))
        self.assertLessEqual(len(out[0]["why"]), CAP)
        self.assertEqual(sentences(out[0]["why"]), 2)
        self.assertNotRegex(out[0]["why"], r"\d\d (Nov|Dec) ")              # day and time, never the date


def suggested(players, entries):
    cards = [{k: v for k, v in p.items() if k != "_ko"} for p in players]
    return SG.week_late_swap({"players": cards, "late_swap": entries, "generated_at": "2026-12-01T16:50:00Z"})


class SharedSurnames(unittest.TestCase):
    """Two players on the roster with one surname (review, 2 Dec 2026: "Auto-sub Washington for
    Washington", "Washington covers Washington", "Move Brown to FLEX, Brown to RB"): each is named
    with his first name, in the card and in the suggestion; everyone else keeps his last name."""

    def test_short_names(self):
        nm = SG.short_names(["Parker Washington", "Malik Washington", "A.J. Brown", "Chase Brown", "Travis Etienne Jr.",
                             "Travis Etienne", "Marvin Harrison Jr.", "Denver Broncos", None])
        self.assertEqual(nm("Parker Washington"), "Parker Washington")
        self.assertEqual(nm("Malik Washington"), "Malik Washington")
        self.assertEqual(nm("A.J. Brown"), "AJ Brown")                   # no full stop: never a sentence end
        self.assertEqual(nm("Chase Brown"), "Chase Brown")
        self.assertEqual(nm("Travis Etienne Jr."), "Etienne")            # the same man with and without "Jr." is one
        self.assertEqual(nm("Marvin Harrison Jr."), "Harrison")
        self.assertEqual(nm("Denver Broncos"), "Broncos")
        self.assertEqual(nm("Somebody Else"), "Else")                    # not on the roster: his last name
        self.assertEqual(nm(None), "?")
        self.assertEqual(SG.short_names([])("Michael Penix Sr"), "Penix")
        self.assertEqual(sentences(nm("A.J. Brown") + " 72% to play."), 1)

    def test_the_auto_sub(self):
        players, starters = named(TWINS, Etienne={"pos": "WR", "exp_pts": 8.0, "healthy_pts": 8.0, "_ko": SUN}, bWR={"exp_pts": 5.0},
                                  Smith={"_ko": LATE})
        _, entries, _ = plan(players, starters)
        self.assertEqual(text_of(entries, "Smith"),
                         "Auto-sub Malik Washington for Parker Washington by Sun 20:00.")
        self.assertEqual([x["text"] for x in suggested(players, entries)], ["Auto-sub Malik Washington for Parker Washington by Sun 20:00"])

    def test_the_slot_trade(self):
        # The starter and the man he trades slots with share a surname; the sub does not.
        players, starters = named({**REAL, "Smith": "Abe Brown", "McConkey": "Cal Brown", "rb2": "Ray Stone"})
        _, entries, _ = plan(players, starters)
        self.assertEqual(text_of(entries, "Smith"), "Move Abe Brown to FLEX, Cal Brown to WR; auto-sub Etienne by Sun 20:00.")
        within_cap(self, text_of(entries, "Smith"))

    def test_the_manual_swap(self):
        players, starters = named(TWINS)
        entries = plan(players, starters, settings={})[1]
        t = text_of(entries, "Smith")
        self.assertEqual(t, "Start Parker Washington at FLEX. If he sits, swap in Malik Washington (9.6, Sun 23:25); "
                            "Parker Washington 72% to play, 14.0 healthy.")
        within_cap(self, t)
        # The suggestion: the backup is named in full here too (on the card his name is nowhere else).
        self.assertEqual([(x["text"], x["why"]) for x in suggested(players, entries)],
                         [("Questionable Parker Washington: Malik Washington is your late swap",
                           t)])

    def test_covers(self):
        q = {"injury": {"status": "Questionable"}, "p_play": 0.85}
        # Auto-subs: the one sub who fits covers the other starter in doubt.
        players, starters = named(TWINS, rb2=q)
        players = [p for p in players if p["id"] not in ("bWR", "bTE")]
        _, entries, _ = plan(players, starters)
        self.assertEqual(text_of(entries, "rb2"), "Auto-sub a free agent for Chase Brown by Sun 20:00. "
                                                  "Malik Washington covers Parker Washington.")
        # A locked-in pair.
        players, starters = named(TWINS, Etienne={"_ko": SUN, "locked": True}, Smith={"_ko": LATE}, McConkey={"_ko": MON})
        _, entries, _ = plan([p for p in players if p["id"] not in ("bWR", "bTE")], starters)
        self.assertEqual(text_of(entries, "Smith"), "Locked if set: Malik Washington covers Parker Washington. "
                                                    "If not set, no bench sub is left.")
        # The manual plan: the one later bench player is held for someone else.
        players, starters = named(TWINS, McConkey={**q, "_ko": SUN})
        entries = plan([p for p in players if p["id"] not in ("bWR", "bTE")], starters, settings={})[1]
        self.assertEqual(text_of(entries, "McConkey"), "Start or sit AJ Brown by Sun 20:00: no late swap left. AJ Brown 85% to play, 10.5 healthy; "
                                                       "Malik Washington covers Parker Washington.")
        for e in entries:
            within_cap(self, e["text"])

    def test_no_variant_leaves_a_shared_surname_bare(self):
        pairs = {"Washington": ("Parker", "Malik"), "Brown": ("AJ", "Chase")}
        n = both = 0
        for settings in (ON, {**ON, "max_subs": 1}, {**ON, "sub_start_time_eligibility": 1}, {}):
            for players, starters in Words.rosters(self, TWINS):
                on = " ".join(p["name"] for p in players)
                # A surname two men on this roster share is never written without a first name.
                bare = [re.compile("".join(f"(?<!{f} )" for f in firsts) + last) for last, firsts in pairs.items()
                        if on.count(last) == 2]
                _, entries, _ = plan(players, starters, settings=settings)
                for e in entries:
                    n += 1
                    both += len(bare) == 2
                    for b in bare:
                        self.assertIsNone(b.search(e["text"]), e["text"])
                    within_cap(self, e["text"])
                for x in suggested(players, entries):
                    for b in bare:
                        self.assertIsNone(b.search(x["text"] + " " + x["why"]), x)
        self.assertGreater(n, 250)
        self.assertGreater(both, 100)


class UnknownListing(unittest.TestCase):
    """A starter whose listing status.py doesn't know ("Day-To-Day"): the suggestion's why gives the
    listing and "check news" and still keeps the cap (review, 2 Dec 2026: 150 characters, three
    sentences)."""
    ODD = {"injury": {"status": "Day-To-Day"}}

    def why(self, players, starters, settings=ON):
        _, entries, _ = plan(players, starters, settings=settings)
        out = [x for x in suggested(players, entries) if "in doubt" in x["text"]]
        if not out:                       # he has an auto-sub: that suggestion's why is the card's own text
            self.assertTrue(any(e["kind"] == "auto_sub" and e["player_id"] == "Smith" for e in entries))
            return None
        self.assertEqual(len(out), 1)
        self.assertLessEqual(len(out[0]["why"]), CAP, out[0]["why"])
        self.assertLessEqual(sentences(out[0]["why"]), 2, out[0]["why"])
        self.assertIn("check news", out[0]["why"])
        return out[0]["why"]

    def test_no_bench_sub_fits(self):
        players, starters = named(Smith=self.ODD)
        players = [p for p in players if p["id"] not in ("Etienne", "bWR", "bTE")]
        # With the listing in the action the reason is over the cap and gives way; the suggestion's title says it.
        self.assertEqual(self.why(players, starters), "Auto-sub a free agent for Smith by Sun 20:00 (listed 'Day-To-Day': check news). "
                                                      "No bench player can cover him.")
        self.assertEqual(self.why(players, starters, settings={}),
                         "Start or sit Smith by Sun 20:00: no later bench cover (listed 'Day-To-Day': check news). "
                         "Smith 72% to play, 14.0 healthy.")                 # "holding Bowers out costs 9.0" gave way

    def test_a_late_swap(self):
        players, starters = named(Smith=self.ODD)
        self.assertEqual(self.why(players, starters, settings={}), "Start Smith at FLEX (listed 'Day-To-Day': check news). "
                                                                   "If he sits, swap in Etienne (9.6, Sun 23:25); Smith 72% to play, 14.0 healthy.")

    def test_long_names_and_a_long_listing(self):
        for names in (LONG, TWINS):
            for st in ("Day-To-Day", "A Very Long Unknown Listing Of Many Words"):
                players, starters = named(names, Smith={"injury": {"status": st}})
                n = 0
                for drop in ((), ("Etienne", "bWR", "bTE")):
                    for settings in (ON, {}):
                        why = self.why([p for p in players if p["id"] not in drop], starters, settings)
                        if why is not None:
                            n += 1
                            self.assertIn(f"isted '{st[:24]}'", why)
                self.assertEqual(n, 3)        # the manual swap, and nobody to cover him with and without auto-subs

    def test_the_cap_helper(self):
        cap = SG._capped
        self.assertEqual(cap("One", "two; three"), "One. two; three.")
        self.assertEqual(cap("A" * 100, "b" * 30 + "; " + "c" * 30), "A" * 100 + ". " + "b" * 30 + ".")   # the last clause goes
        self.assertEqual(cap("A" * 120, "b" * 30), "A" * 120 + ".")                                       # then the sentence
        self.assertEqual(len(cap("A" * 300)), CAP)
        self.assertEqual(SG.WHY_MAX, model.SAY_MAX)


class NoNumbers(unittest.TestCase):
    """Owner, 5 Dec 2026: "How can you add two scores to determine the outcome? Two different players.
    Remove the numbers of the auto sub. Just recommend an auto sub." Every card a league with
    auto-subs writes for an auto-sub (or a locked-in pair, or nobody to cover him) carries no digit
    but the deadline's time. The planner's choice is unchanged (Etienne, the owner's shape)."""

    def test_no_digits_but_the_time(self):
        import re
        shapes = [owner_shape(), named(), named(Etienne={"injury": {"status": "Questionable"}, "p_play": 0.7}),
                  named(Etienne={"locked": True, "_ko": SUN - timedelta(hours=1)})]
        players, starters = named()
        players = [p for p in players if p["id"] not in ("Etienne", "bWR", "bTE")]
        shapes.append((players, starters))
        seen = 0
        for players, starters in shapes:
            _, entries, _ = plan(players, starters)
            for e in entries:
                if e["kind"] != "auto_sub" and "auto_sub" not in e and "free agent" not in e["text"]:
                    continue      # a manual late swap beyond the allowance keeps its numbers
                seen += 1
                left = re.sub(r"\b\d{1,2}:\d\d\b", "", e["text"])
                self.assertNotRegex(left, r"\d", e["text"])
        self.assertGreaterEqual(seen, 4)
        _, entries, _ = plan(*named())
        self.assertEqual(auto(entries)[0]["sub"]["player_id"], "Etienne")
        self.assertEqual(auto(entries)[0]["text"], "Move Smith to FLEX, McConkey to WR; auto-sub Etienne by Sun 20:00.")


class ReviewPriority(unittest.TestCase):
    """Review, 5 Dec 2026. (1) The allowance goes by expected gain: the starter whose miss puts most at
    stake, (1 - chance) x value, and the plan whose subs win back most, (1 - chance) x the sub's
    expected points. An unlisted starter under 10% to miss keeps only the star: no card when uncovered.
    (2) A sound sub has no listing and is at least 50% to play; then expected points."""

    def shape(self):
        # Smith Questionable 80% (14), rb1 unlisted 93% (15), wr2 94%, QB 94%; two auto-subs, one good sub.
        players, starters = owner_shape(
            Smith={"injury": {"status": "Questionable"}, "p_play": 0.8, "healthy_pts": 14.0, "exp_pts": 11.2},
            rb1={"p_play": 0.93, "healthy_pts": 15.0, "exp_pts": 14.0},
            wr2={"p_play": 0.94, "healthy_pts": 13.0, "exp_pts": 12.2},
            qb={"p_play": 0.94, "healthy_pts": 20.0, "exp_pts": 18.8})
        return players, starters

    def test_the_questionable_starter_gets_the_best_sub_and_the_only_card(self):
        players, starters = self.shape()
        _, entries, _ = plan(players, starters)
        a = {e["player_id"]: e for e in auto(entries)}
        self.assertIn("Smith", a)
        best = max((p for p in players if p["id"] in ("Etienne", "bWR", "bTE")), key=lambda p: p["exp_pts"])
        self.assertEqual(a["Smith"]["sub"]["player_id"], best["id"])      # the best sub goes to the 80% starter
        others = [e for e in entries if e["player_id"] != "Smith" and e["kind"] != "auto_sub"]
        self.assertEqual(others, [], [e["text"] for e in others])           # slight doubts: the star only
        self.assertEqual(len(entries), len(a))
        model.stamp_in_doubt(players)
        self.assertTrue(all(p["in_doubt"] for p in players if p["id"] in ("rb1", "wr2")))
        # An unlisted QB at 94% is over the QB cut (status.in_doubt_p("QB") 0.83; owner, 24 Dec 2026): no star.
        self.assertFalse(next(p for p in players if p["id"] == "qb")["in_doubt"])

    def test_breaking_the_priority_or_the_slight_rule_fails(self):
        from unittest import mock
        players, starters = self.shape()
        # Back to "most valuable first" with the old cover order: rb1 (15) takes the first look.
        with mock.patch.object(model, "miss_gain", lambda q, b: (q.get("healthy_pts") or 0) if b is None else -(b.get("exp_pts") or 0)):
            _, entries, _ = plan(players, starters)
        self.assertNotEqual([e["player_id"] for e in auto(entries)][:1], ["Smith"])
        with mock.patch.object(model, "slight_doubt", lambda p: False):
            _, entries, _ = plan(*self.shape())
        self.assertTrue(any(e["kind"] != "auto_sub" for e in entries))   # no-cover cards for the slight doubts

    def test_a_sound_sub_is_unlisted_and_at_least_even(self):
        self.assertTrue(model.sub_sound({"injury": {"status": None}, "p_play": 0.7}))
        self.assertTrue(model.sub_sound({"injury": {"status": None}, "p_play": None}))
        self.assertFalse(model.sub_sound({"injury": {"status": None}, "p_play": 0.45}))
        self.assertFalse(model.sub_sound({"injury": {"status": "Questionable"}, "p_play": 0.97}))
        # A 70% unlisted bench player is a sound sub (the card never says "in doubt" for him) and is
        # ranked on expected points: Etienne 7.8 healthy at 70% (5.5) loses to Douglas 7.5 sure.
        players, starters = named(Etienne={"pos": "WR", "exp_pts": 5.5, "healthy_pts": 7.8, "p_play": 0.70, "_ko": SUN},
                                  bWR={"exp_pts": 7.5, "healthy_pts": 7.5, "p_play": 1.0, "_ko": SUN},
                                  Smith={"_ko": LATE, "p_play": 0.63, "healthy_pts": 13.2, "exp_pts": 8.4})
        _, entries, _ = plan(players, starters)
        e = auto(entries)[0]
        self.assertEqual(e["sub"]["player_id"], "bWR")
        self.assertFalse(e["sub"]["in_doubt"])
        players, starters = named(Etienne={"pos": "WR", "exp_pts": 8.5, "healthy_pts": 9.0, "p_play": 0.94, "_ko": SUN},
                                  bWR={"exp_pts": 7.5, "p_play": 1.0, "_ko": SUN})
        self.assertEqual(auto(plan(players, starters)[1])[0]["sub"]["player_id"], "Etienne")   # 94% unlisted: sound
        with __import__("unittest").mock.patch.object(model, "sub_sound", lambda p: not model._in_doubt(p)):
            self.assertEqual(auto(plan(players, starters)[1])[0]["sub"]["player_id"], "bWR")   # the 95% bar would pass him over


class OneInDoubtRule(unittest.TestCase):
    """Coverage audit P2 (4 Dec 2026): one "in doubt" rule (status.in_doubt). A starter at 92% to play
    with no listing is starred on the page (players[].in_doubt), gets an auto-sub, and is covered by
    the "check news" suggestion when nothing else plans for him."""

    def shape(self):
        # 88%: unlisted and 12% to miss (a slight doubt, under 10% to miss, keeps only the star: below).
        return owner_shape(Smith={"injury": {"status": None}, "p_play": 0.88, "exp_pts": 12.3, "healthy_pts": 14.0})

    def setUp(self):
        # The cuts on the served scale (the pair off), where a 12% miss is a full doubt; with the play-chance pair
        # on (derived_r6, 23 Dec 2026) the slight-miss cut is 0.70: test_with_the_pair_on_he_keeps_only_the_star.
        from unittest import mock
        import derived_r6
        p = mock.patch.object(derived_r6, "ON", frozenset())
        p.start()
        self.addCleanup(p.stop)

    def test_with_the_pair_on_he_keeps_only_the_star(self):
        from unittest import mock
        import derived_r6
        with mock.patch.object(derived_r6, "ON", frozenset({"PLAY_CALIB", "PLAY_CALIB_CUTS", "PLAYS_HURT"})):
            players, starters = self.shape()
            smith = next(p for p in players if p["id"] == "Smith")
            # the 0.70 cut reads only a chance play_calib recalibrated (the report's own kept in matrix)
            smith["matrix"] = dict(smith.get("matrix") or {}, p_play_report=0.70)
            _, entries, final = plan(players, starters)
            b = self.board(players, final, [])
            self.assertTrue(smith["in_doubt"])                                              # still starred
            self.assertEqual(SG.week_risks(b), [])                                          # no "check news" line
            smith["matrix"].pop("p_play_report")       # a chance the layer never touched: today's 0.10, the full card
            self.assertTrue(any("Check news" in r["text"] for r in SG.week_risks(b)))

    def board(self, players, final, late_swap):
        model.stamp_in_doubt(players)
        return {"generated_at": "2026-12-04T12:00:00Z", "players": players, "late_swap": late_swap,
                "lineup": [{"slot": sl, "player_id": pid} for sl, pid in final]}

    def test_an_unlisted_starter_at_88_percent_is_starred_auto_subbed_and_checked(self):
        players, starters = self.shape()
        _, entries, final = plan(players, starters)
        self.assertEqual([e["player_id"] for e in auto(entries)], ["Smith"])
        self.assertTrue(auto(entries)[0]["sub"]["player_id"])
        b = self.board(players, final, entries)
        smith = next(p for p in players if p["id"] == "Smith")
        self.assertTrue(smith["in_doubt"])                       # the page's asterisk reads this
        self.assertEqual(SG.week_risks(b), [])                   # covered by his auto-sub
        b["late_swap"] = []                                      # with nothing planned for him ...
        risks = SG.week_risks(b)
        self.assertEqual(len(risks), 1)                          # ... the risk suggestion names him
        self.assertIn("Smith", risks[0]["text"])
        self.assertIn("88% to play", risks[0]["why"])

    def test_a_healthy_starter_at_96_percent_is_not_in_doubt(self):
        players, starters = owner_shape(Smith={"injury": {"status": None}, "p_play": 0.96})
        _, entries, final = plan(players, starters)
        self.assertEqual(auto(entries), [])
        b = self.board(players, final, [])
        self.assertFalse(next(p for p in players if p["id"] == "Smith")["in_doubt"])
        self.assertEqual(SG.week_risks(b), [])

    def test_breaking_the_shared_rule_in_any_caller_fails(self):
        from unittest import mock
        # The planner back on "a listing only" (the pre-P2 model._in_doubt): no auto-sub for him.
        players, starters = self.shape()
        listing_only = lambda p: model.AV.is_questionable(p["injury"]["status"]) or model.hurt_pending(p)  # noqa: E731
        with mock.patch.object(model, "_in_doubt", listing_only):
            _, entries, _ = plan(players, starters)
        self.assertEqual(auto(entries), [], "the pre-P2 planner should miss him (this test's premise)")
        # The suggestion back on its own 85% threshold: silent about him.
        players, starters = self.shape()
        _, entries, final = plan(players, starters)
        b = self.board(players, final, [])
        with mock.patch.object(SG, "_doubt", lambda p: (p.get("p_play") or 1) < 0.85):
            self.assertEqual(SG.week_risks(b), [], "the pre-P2 suggestion should miss him (premise)")
        self.assertEqual(len(SG.week_risks(b)), 1)
        # The flag on the board follows the shared rule, not a copy.
        with mock.patch.object(model.AV, "IN_DOUBT_P", 0.85):
            model.stamp_in_doubt(players)
        self.assertFalse(next(p for p in players if p["id"] == "Smith")["in_doubt"])


if __name__ == "__main__":
    unittest.main()
