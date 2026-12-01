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
        self.assertTrue(self.e["text"].startswith(
            "Move Smith to FLEX (swap with McConkey) and set Etienne (9.6) as his auto-sub. "
            "If Smith is inactive, Sleeper puts Etienne in for you. Set it in the Sleeper mobile app before "),
            self.e["text"])
        self.assertNotIn("swap in", self.e["text"])

    def test_deadline_is_the_earliest_kickoff_of_the_pair_and_the_partner(self):
        self.assertEqual(self.e["deadline_utc"], model.iso(SUN))
        self.assertIn(f"before {sast(SUN)} SAST.", self.e["text"])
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
        self.assertTrue(e["text"].startswith("Set bWR (10.0) as Smith's auto-sub."), e["text"])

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
        self.assertTrue(e["text"].startswith("No bench player can be qb's auto-sub"), e["text"])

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
        self.assertIn(f"before {sast(THU + timedelta(hours=1))} SAST", auto(entries)[0]["text"])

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
        self.assertTrue(other["text"].startswith("No bench player can be wr2's auto-sub (nobody who fits his slot"),
                        other["text"])
        self.assertNotEqual((other.get("backup") or {}).get("player_id"), "Etienne")

    def test_the_text_names_who_holds_the_only_sub(self):
        players, starters = owner_shape(wr2={"injury": {"status": "Questionable"}})
        players = [p for p in players if p["id"] not in ("Etienne", "bTE")]   # bWR fits either receiver
        _, entries, _ = plan(players, starters)
        self.assertEqual([e["sub"]["player_id"] for e in auto(entries)], ["bWR"])
        other = next(e for e in entries if e["player_id"] == "wr2")
        self.assertTrue(other["text"].startswith("No bench player is left to be wr2's auto-sub: bWR is Smith's. "),
                        other["text"])

    def test_more_in_doubt_than_max_subs(self):
        players, starters = owner_shape(wr2={"injury": {"status": "Questionable"}})
        _, entries, _ = plan(players, starters, settings={**ON, "max_subs": 1})
        a = auto(entries)
        self.assertEqual([e["player_id"] for e in a], ["Smith"])          # the higher value gets the sub
        self.assertEqual(a[0]["auto_subs_used"], 1)
        rest = next(e for e in entries if e["player_id"] == "wr2")
        self.assertEqual((rest["kind"], rest["auto_sub"]), ("late_swap", "none_left"))
        self.assertTrue(rest["text"].startswith("Your 1 auto-sub is used on Smith, so plan a late swap for wr2."),
                        rest["text"])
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
        self.assertNotIn("in doubt himself", e["text"])
        # Nobody sound fits: the questionable one, and the text says so.
        players = [p for p in players if p["id"] not in ("bWR", "bTE")]   # bTE could take a FLEX
        _, entries, _ = plan(players, starters)
        e = next(e for e in entries if e["player_id"] == "Smith")
        self.assertEqual(e["sub"]["player_id"], "Etienne")
        self.assertTrue(e["sub"]["in_doubt"])
        self.assertIn("Etienne is in doubt himself (Questionable): nobody sounder fits, so check news on both.",
                      e["text"])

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
                self.assertNotIn("Set it in the Sleeper mobile app", e["text"])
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
        self.assertTrue(e["text"].startswith(
            "If you set Etienne as Smith's auto-sub, the pair is locked in since Etienne kicked off "
            f"({sast(SUN)} SAST): leave Smith where he is. If Smith is inactive"), e["text"])
        self.assertIn("If you didn't set one, no bench player can still be his sub.", e["text"])
        for bad in ("swap in", "already starts", "locks empty", "Set it in the Sleeper mobile app"):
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
        self.assertIn("If you didn't set one, set bWR (6.0) as his auto-sub before", e["text"])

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
        self.assertTrue(e["text"].startswith("Your 1 auto-sub is used on Smith"), e["text"])

    def test_a_kicked_off_sub_is_locked_in_with_one_starter_only(self):
        players, starters = self.shape(wr2={"injury": {"status": "Questionable"}, "_ko": LATE})
        players = [p for p in players if p["id"] not in ("bWR", "bTE")]
        _, entries, _ = plan(players, starters, first_lock=THU, settings={**ON, "max_subs": 3})
        li = [e for e in entries if e.get("locked_in")]
        self.assertEqual([e["player_id"] for e in li], ["Smith"])        # the higher value
        w = next(e for e in entries if e["player_id"] == "wr2")
        self.assertEqual((w["kind"], w["auto_sub"]), ("late_swap", "none_eligible"))
        # No bench cover: said plainly, never "McConkey plays later but already starts".
        self.assertEqual(w["text"], "No bench player can be wr2's auto-sub (nobody who fits his slot is expected "
                         "to play). Nobody on your bench can take his place. If wr2 is ruled out, his slot stays "
                         f"empty unless you pick up a free agent who fits it and set him as wr2's auto-sub before "
                         f"{sast(LATE)} SAST.")
        self.assertIsNone(w["later_starter"])
        # Out of auto-subs: no promise of one.
        _, entries, _ = plan(players, starters, first_lock=THU, settings={**ON, "max_subs": 1})
        w = next(e for e in entries if e["player_id"] == "wr2")
        self.assertEqual(w["auto_sub"], "none_eligible")
        self.assertTrue(w["text"].endswith("unless you pick up a free agent who plays later and swap him in yourself."),
                        w["text"])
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
        self.assertIn(f"before {sast(early)} SAST.", e["text"])

    def test_a_sub_who_plays_first_says_the_pair_locks_before_the_inactives(self):
        players, starters = owner_shape(Etienne={"_ko": SUN}, Smith={"_ko": LATE}, McConkey={"_ko": MON})
        _, entries, _ = plan(players, starters)
        e = next(e for e in entries if e["player_id"] == "Smith")
        self.assertIn("Etienne plays first, so the pair locks at his kickoff, before Smith's inactives are out "
                      f"(~{sast(LATE - model.INACTIVES_BEFORE)} SAST); if Smith sits, Etienne's points count.",
                      e["text"])
        _, entries, _ = plan(*owner_shape())
        self.assertNotIn("plays first", auto(entries)[0]["text"])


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
        self.assertEqual(out[0]["text"], "Set an auto-sub for Smith: Etienne")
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
        self.assertIn("Set an auto-sub for Foxtrot: Hotel", names)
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

if __name__ == "__main__":
    unittest.main()
