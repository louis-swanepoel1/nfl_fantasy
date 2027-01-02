"""Waiver decisions (CLAUDE.md "Waivers") not already covered by test_waiver_streams and test_offline:
  - no flip-flopping: a player I dropped this week (and haven't re-added) is never suggested as an add
    (waivers.recent_drops, and on the fixture board);
  - the rank's rest-of-season value counts Weeks 15-17 1.5x (Ctx.ros);
  - bid tiers by lineup worth (need / starter now / later), each capped at my value and my FAAB
    (bid_value.suggest_bid; the starter-now tier and the value cap are in test_offline).
Offline and synthetic.
    python -m unittest tests.test_waiver_rules -v
"""
import copy
import sys
import unittest
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import bid_value  # noqa: E402
import fixtures  # noqa: E402
import model  # noqa: E402
import status as AV  # noqa: E402
import waivers  # noqa: E402

ME, WK = 1, fixtures.WEEK


def tx(pid, kind, hours_ago, now, roster=ME, leg=WK, status="complete"):
    ms = int((now - timedelta(hours=hours_ago)).timestamp() * 1000)
    return {"type": "free_agent", "status": status, "status_updated": ms, "created": ms, "leg": leg,
            kind: {pid: roster}}


_SWITCH_OFF = []


def setUpModule():
    """These tests pin today's mechanics with team_weight.MODE "today" (rule 8's old 1.5 weights) and the list bar off
    (every row that plays for me listed); their ON states (owner, 23 Dec 2026: "Flat now, log per-team"; "List 1.0+, claim from 0.5") are
    tested in tests/test_team_weight.py and tests/test_add_bar.py."""
    from unittest import mock as _m
    for p in (_m.patch("team_weight.MODE", "today"), _m.patch("waivers.LIST_BAR", 0.0)):
        p.start()
        _SWITCH_OFF.append(p)


def tearDownModule():
    while _SWITCH_OFF:
        _SWITCH_OFF.pop().stop()


class RecentDrops(unittest.TestCase):
    def setUp(self):
        self.now = fixtures.inputs().now

    def drops(self, *t):
        return waivers.recent_drops(list(t), ME, WK, self.now)

    def test_a_drop_this_week_is_remembered(self):
        self.assertEqual(self.drops(tx("20", "drops", 30, self.now)), {"20"})

    def test_re_added_since_is_forgotten(self):
        self.assertEqual(self.drops(tx("20", "drops", 30, self.now), tx("20", "adds", 5, self.now)), set())

    def test_added_before_the_drop_still_counts(self):
        self.assertEqual(self.drops(tx("20", "adds", 60, self.now), tx("20", "drops", 30, self.now)), {"20"})

    def test_only_my_completed_drops(self):
        self.assertEqual(self.drops(tx("20", "drops", 30, self.now, roster=2),
                                    tx("21", "drops", 30, self.now, status="failed")), set())

    def test_an_earlier_week_counts_only_inside_the_window(self):
        self.assertEqual(self.drops(tx("20", "drops", 3 * 24, self.now, leg=WK - 1)), {"20"})      # 3 days ago
        self.assertEqual(self.drops(tx("20", "drops", 9 * 24, self.now, leg=WK - 1)), set())       # 9 days ago


def names(block):
    return {t.get("name") for t in block} if isinstance(block, list) else set()


class NoFlipFlop(unittest.TestCase):
    """On the fixture board, Free Lima is a target; once I have dropped him this week he is no add anywhere."""

    @classmethod
    def setUpClass(cls):
        cls.before = model.build_board(fixtures.inputs())["waivers"]
        inp = fixtures.inputs()
        inp.waiver = copy.deepcopy(inp.waiver)
        inp.waiver["transactions"].append(tx("20", "drops", 20, inp.now))
        cls.after = model.build_board(inp)["waivers"]

    def test_he_was_a_target(self):
        self.assertIn("Free Lima", names(self.before["targets"]))

    def test_dropped_this_week_never_suggested(self):
        self.assertEqual(self.after["recent_drops"], ["Free Lima"])
        for key in ("targets", "second_look", "spikes"):
            self.assertNotIn("Free Lima", names(self.after.get(key)), key)
        self.assertNotIn("Free Lima", repr(self.after.get("plan")))


class InDoubtFlag(unittest.TestCase):
    """Each target row carries in_doubt by the shared rule (status.in_doubt on his listing and this
    week's chance), the page's and the smoke test's one source; display only."""

    def test_every_target_follows_the_shared_rule(self):
        # A healthy row beside him needs a week he'd play for me (owner, 11 Dec 2026): "21" covers a bye.
        from test_waiver_streams import TargetsUseTheDropsRule
        with TargetsUseTheDropsRule.rb21_starts_once():
            inp = fixtures.inputs()
            inp.sleeper_players = copy.deepcopy(inp.sleeper_players)
            inp.sleeper_players["20"]["injury_status"] = "Questionable"
            w = model.build_board(inp)["waivers"]
        self.assertTrue(w["targets"])
        for t in w["targets"]:
            self.assertIs(t["in_doubt"], AV.in_doubt(t.get("injury"), t.get("this_week_p_play")), t["name"])
        lima = next(t for t in w["targets"] if t["name"] == "Free Lima")
        self.assertTrue(lima["in_doubt"], "Questionable: in doubt")
        self.assertFalse(next(t for t in w["targets"] if t["name"] != "Free Lima")["in_doubt"])


class PlayoffWeighting(unittest.TestCase):
    def test_weeks_15_to_17_count_1_5x(self):
        late = {12: 10.0, 13: 10.0, 14: 10.0, 15: 20.0, 16: 20.0, 17: 20.0}
        flat = {w: 15.5 for w in late}
        ros = model.Ctx.ros
        self.assertAlmostEqual(ros(None, late)["value"], (30 + 1.5 * 60) / 7.5, places=2)      # 16.0
        self.assertAlmostEqual(ros(None, flat)["value"], 15.5)
        self.assertGreater(ros(None, late)["value"], ros(None, flat)["value"])      # unweighted he'd rank below (15.0)

    def test_a_bye_counts_as_a_zero_week(self):
        self.assertAlmostEqual(model.Ctx.ros(None, {13: 12.0, 14: None, 15: 12.0})["value"], (12 + 18) / 3.5, places=2)


class BidTiers(unittest.TestCase):
    MARKET = {"likely": 7, "p75": 12, "p90": 20}

    def test_tier_by_lineup_worth(self):
        # An empty spot bids over the 75th since the owner's switch of 23 Dec 2026 (Stage 10); the 90th before.
        self.assertEqual(bid_value.suggest_bid(50, self.MARKET, 100, "bench", need=True)[0], 13)     # p75 + 1
        self.assertEqual(bid_value.suggest_bid(50, self.MARKET, 100, "starter now")[0], 13)          # p75 + 1
        self.assertEqual(bid_value.suggest_bid(50, self.MARKET, 100, "starter soon")[0], 8)          # likely + 1 (NO_RUSH 1.0)
        self.assertEqual(bid_value.suggest_bid(5, self.MARKET, 100, "starter soon")[:2], (1, "below market"))

    def test_every_tier_capped_at_my_faab(self):
        for cls, need in (("bench", True), ("starter now", False), ("starter soon", False), ("future", False)):
            for left in (0, 1, 6, 15):
                sug = bid_value.suggest_bid(300, self.MARKET, left, cls, need=need)[0]
                self.assertLessEqual(sug, left, (cls, left))
                self.assertGreaterEqual(sug, 0)



class OneBidSentence(unittest.TestCase):
    """The page's smoke test fails on "Worth $N to you" (the old bid sentence; one fact once, owner, 2 Dec 2026).
    No build-side text may start a sentence that way either: the K/DEF switch's capped bid did, in a data state
    the fixtures never reached (found on the first build with the blend on, 6 Dec 2026)."""

    def test_no_waiver_text_reads_as_the_old_bid_sentence(self):
        import re as _re
        from pathlib import Path as _P
        src = (_P(__file__).resolve().parents[1] / "scripts" / "waivers.py").read_text()
        self.assertEqual(_re.findall(r"Worth \$\{[^}]*\}[^\"]{0,12} to you", src), [])

# ---------------------------------------------------------------------------
# One method per quantity, second wave (reports/helpers_wave2.md): waivers reads week-keyed dicts
# through weekkeys, statuses through the status table and slots from the league's roster_positions.
# ---------------------------------------------------------------------------
def _str_keys(d):
    return {str(k): v for k, v in d.items()}


class WaveTwoWeekKeys(unittest.TestCase):
    """The same answer on the in-memory board (int weeks) and its JSON round trip (str weeks)."""
    WEEKLY = {12: 10.0, 13: None, 14: 8.0, 15: 12.0, 16: 9.0, 17: 11.0}

    def test_cand_entry(self):
        self.assertEqual(waivers.cand_entry("p", "WR", 7.0, _str_keys(self.WEEKLY), 12),
                         waivers.cand_entry("p", "WR", 7.0, self.WEEKLY, 12))
        self.assertEqual(waivers.cand_entry("p", "WR", 7.0, _str_keys(self.WEEKLY), 12)["weekly"][15], 12.0)

    def test_unhooked_week(self):
        for wk in (12, 13, 14):
            self.assertEqual(waivers.unhooked_week({"weekly": _str_keys(self.WEEKLY)}, None, wk),
                             waivers.unhooked_week({"weekly": self.WEEKLY}, None, wk), wk)
        self.assertEqual(waivers.unhooked_week({"weekly": _str_keys(self.WEEKLY)}, None, 14), 8.0)

    def test_drop_cost_reads_a_pickup_with_str_weeks(self):
        cards = [{"id": "a", "pos": "WR", "ros": {"weekly": {w: 9.0 for w in range(12, 18)}}},
                 {"id": "b", "pos": "WR", "ros": {"weekly": _str_keys({w: 7.0 for w in range(12, 18)})}}]
        dc = waivers.DropCost(["WR", "WR"], cards, 12)
        add = {w: 8.0 for w in range(13, 18)}
        want = dc.loss("b", ("WR", add))
        self.assertLess(want, 0)                                    # the pickup beats b every week
        self.assertEqual(dc.loss("b", ("WR", _str_keys(add))), want)
        self.assertEqual(dc.weekly_loss("b", ("WR", _str_keys(add))), dc.weekly_loss("b", ("WR", add)))

    def test_no_week_key_copies_left(self):
        """No `{int(w): ...}`, `str(w)` or private weekkeys import in waivers.py, trades.py or
        returns.py: read week-keyed dicts with weekkeys.wk_get / wk_items."""
        import re
        for name in ("waivers.py", "trades.py", "returns.py"):
            text = (ROOT / "scripts" / name).read_text()
            hits = [ln.strip() for ln in text.splitlines()
                    if re.search(r"\bint\(w\)|\bstr\((w|wk|week)\)|import weekkeys as", ln)]
            self.assertEqual(hits, [], name)


class WaveTwoStatuses(unittest.TestCase):
    def test_no_status_list_or_slot_table_of_their_own(self):
        """waivers.py, trades.py and returns.py keep no copy of the old status lists or slot tables,
        and import the shared modules by the one convention (inventory 5.0)."""
        import re
        legacy = re.compile(r"SOFT_OUT|UNAVAILABLE|OUT_STATUSES|LONG_OUT|SEASON_OUT|LIVE_IR|SLEEPER_OUT|WEEK_OUT|"
                            r"SLOT_ELIGIBLE|\bELIG\b|FLEX_SLOTS|DEFAULT_SLOTS|LINEUP_MIN")
        for name in ("waivers.py", "trades.py", "returns.py"):
            text = (ROOT / "scripts" / name).read_text()
            self.assertEqual([ln.strip() for ln in text.splitlines() if legacy.search(ln)], [], name)
            self.assertIn("import status as AV\n", text, name)
            self.assertIsNone(re.search(r"^\s*(import (status|lineup)\s*$|from (status|lineup) import)", text, re.M), name)
        self.assertFalse(hasattr(model, "UNAVAILABLE") or hasattr(model, "SLOT_ELIGIBLE"))

    def test_status_class_follows_the_table(self):
        """waivers.status_class asks the status table: every string in it, in any letter case and
        with a reason in brackets, gets its category's curve. A string nobody listed counts as
        questionable: not ruled out, so no curve."""
        want = {AV.OUT: "Out", AV.DOUBTFUL: "Doubtful", AV.LONG_TERM: "IR", AV.NOT_WITH_TEAM: "IR",
                AV.QUESTIONABLE: None, AV.HEALTHY: None}
        for s, cat in AV.STATUS.items():
            for form in (s, s.upper(), f"{s} (Ankle)"):
                self.assertEqual(waivers.status_class(form), want[cat], form)
        self.assertIsNone(waivers.status_class("Day-To-Day"))
        self.assertIsNone(waivers.status_class(None))
        self.assertIsNone(waivers.status_class("Out", "Coach's Decision"))      # not an injury
        self.assertEqual(waivers.status_class("Sus", "Personal"), "IR")         # a suspension counts whatever

    def test_questionable_heading_reads_the_table(self):
        """"Questionable:" when every starter named is questionable by the table (a listing nobody
        named included, CLAUDE.md's one status rule), else "In doubt:"."""
        def line(*sts):
            ds = [{"name": f"Player{i}", "p_play": 0.8, "status": st, "fits": ["WR"], "kickoff": None, "cover": 0.0}
                  for i, st in enumerate(sts)]
            return waivers.questionable_line(ds, [])
        self.assertTrue(line("Questionable", "QUESTIONABLE").startswith("Questionable:"))
        self.assertTrue(line("Questionable", "Day-To-Day").startswith("Questionable:"))
        self.assertTrue(line("Questionable", None).startswith("In doubt:"))
        self.assertTrue(line("Doubtful").startswith("In doubt:"))


class WaveTwoSlots(unittest.TestCase):
    """DropCost fills the slots it is given (the league's roster_positions, read live), never a
    shape of its own."""

    def test_two_te_slots(self):
        cards = [{"id": t, "pos": "TE", "ros": {"weekly": {w: v for w in range(12, 18)}}}
                 for t, v in (("t1", 9.0), ("t2", 6.0))]
        one = waivers.DropCost(["TE", "FLEX"], cards, 12)
        two = waivers.DropCost(["TE", "TE"], cards, 12)
        self.assertEqual(one.starts("t2"), two.starts("t2"))
        self.assertEqual(waivers.DropCost(["TE", "WR"], cards, 12).starts("t2"), [])

    def test_superflex_starts_a_second_qb(self):
        cards = [{"id": q, "pos": "QB", "ros": {"weekly": {w: v for w in range(12, 18)}}}
                 for q, v in (("q1", 20.0), ("q2", 15.0))]
        self.assertEqual(waivers.DropCost(["QB", "SUPER_FLEX"], cards, 12).starts("q2"), list(range(13, 18)))
        self.assertEqual(waivers.DropCost(["QB", "FLEX"], cards, 12).starts("q2"), [])


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------------------
# Every waiver needs a reason (owner, 1 Jan 2027: "Every waiver needs a reason. If no reason, it's a "gamble".
# Also, no more weeks after this one."): waivers.add_reason, the gamble demotion and the final week's words.
# ---------------------------------------------------------------------------
import re  # noqa: E402

import suggestions  # noqa: E402

LATER = re.compile(r"/wk|a week|rest of season|playoff|W1[8-9]|Week 1[8-9]", re.I)


def _wk(week, starts, replaces=(), gain=2.0):
    return {"week": week, "starts": starts, "p_start": 1.0 if starts else 0.0, "gain": gain if starts else 0.0,
            "replaces": list(replaces) if starts else [], "fills_hole": False}


def _row(cls, weeks=(), replaces_now=(), pos="WR", name="Tutu Turpin", **extra):
    return {"player_id": "9", "name": name, "pos": pos,
            "importance": {"class": cls, "replaces_now": list(replaces_now), "weeks": list(weeks),
                           "gain_wk": 2.0, "pts_over_lineup": 2.0, "value_dollars": 3.0}, **extra}


class AddReason(unittest.TestCase):
    def test_start_now_names_whom_he_beats(self):
        r = waivers.add_reason(_row("starter now", [_wk(17, True, ["Jaylen Waddle"])], ["Jaylen Waddle"]))
        self.assertEqual((r["kind"], r["text"], r["to"]), ("start_now", "Starts at WR over Waddle", "to start over Waddle"))

    def test_start_now_empty_spot(self):
        r = waivers.add_reason(_row("starter now", replaces_now=["empty TE"], pos="TE"))
        self.assertEqual((r["kind"], r["text"]), ("start_now", "Fills the empty TE"))

    def test_later_week_start_bye_and_absence_cover(self):
        row = _row("starter soon", [_wk(15, False), _wk(16, True, ["Cooper Kupp"])])
        r = waivers.add_reason(row, week=15, last=17)
        self.assertEqual((r["kind"], r["text"]), ("start_week", "Starts Week 16 over Kupp"))
        mine = [{"id": "1", "name": "Chris Olave", "pos": "WR", "slot": "WR", "byes": [16], "starter": True},
                {"id": "2", "name": "Puka Nacua", "pos": "WR", "slot": "WR", "byes": [], "starter": True}]
        bye = waivers.add_reason(row, week=15, last=17, cover=lambda w, x: waivers.cover_reason(
            "WR", w, x, mine, {"1": {15: 9.0}, "2": {15: 9.0, 16: 8.0}})[2])
        self.assertEqual((bye["kind"], bye["text"]), ("bye_cover", "Covers Olave's bye Week 16"))
        out = waivers.add_reason(row, week=15, last=17, cover=lambda w, x: waivers.cover_reason(
            "WR", w, x, mine[1:], {"2": {15: 9.0}})[2])
        self.assertEqual((out["kind"], out["text"]), ("absence_cover", "Fills in for Nacua, out Week 16"))

    def test_auto_sub_keeper_block_gamble(self):
        r = waivers.add_reason(_row("bench", auto_sub_for={"name": "DeVonta Smith", "p_play": 0.4}))
        self.assertEqual((r["kind"], r["text"]), ("auto_sub", "Covers Smith (40% to play)"))
        k = waivers.add_reason(_row("future", keeper={"round": 10, "keepable": True, "possible": True, "p_worth": 0.6}))
        self.assertEqual((k["kind"], k["text"]), ("keeper", "Keeper: rd 10"))
        b = waivers.add_reason(_row("bench", block_mark="Block: keeps Turpin from Daybreakers"))
        self.assertEqual((b["kind"], b["text"]), ("block", "Blocks Daybreakers"))
        g = waivers.add_reason(_row("bench"))
        self.assertEqual((g["kind"], g["text"]), ("gamble", "Gamble"))
        self.assertEqual(set(waivers.REASON_KINDS), {"start_now", "start_week", "bye_cover", "absence_cover",
                                                     "auto_sub", "keeper", "block", "gamble"})

    def test_start_leads_block(self):
        r = waivers.add_reason(_row("starter now", replaces_now=["Jaylen Waddle"],
                                    block_mark="Block: keeps Turpin from Daybreakers"))
        self.assertEqual(r["kind"], "start_now")

    def test_final_week_never_a_later_week(self):
        row = _row("starter soon", [_wk(17, False), _wk(18, True, ["Cooper Kupp"])])
        self.assertEqual(waivers.add_reason(row, final_week=True, week=17, last=17)["kind"], "gamble")
        self.assertEqual(waivers.add_reason(row, week=17, last=17)["kind"], "gamble")   # after the last week
        # A block row calls it without week/last: the final week alone must keep a later-week start out.
        self.assertEqual(waivers.add_reason(row, final_week=True)["kind"], "gamble")
        self.assertEqual(waivers.add_reason(row)["kind"], "start_week")

    def test_starter_soon_on_the_chance_of_starting(self):
        """bid_value.classify's "starter soon" also counts a week he is SOON_P+ to start with SOON_GAIN+ points, though
        not a sure start: the reason reads that week, never Gamble (one definition for the class and the reason)."""
        import bid_value
        wk = {"week": 16, "starts": False, "p_start": bid_value.SOON_P, "gain": bid_value.SOON_GAIN,
              "replaces": ["Cooper Kupp"], "fills_hole": False}
        self.assertEqual(bid_value.classify([_wk(15, False), wk], 15, False), "starter soon")
        r = waivers.add_reason(_row("starter soon", [_wk(15, False), wk]), week=15, last=17)
        self.assertEqual((r["kind"], r["text"]), ("start_week", "Starts Week 16 over Kupp"))
        weak = {**wk, "gain": bid_value.SOON_GAIN - 0.1}
        self.assertEqual(waivers.add_reason(_row("starter soon", [weak]), week=15, last=17)["kind"], "gamble")


class PlanNeverClaimsAGamble(unittest.TestCase):
    def test_build_plan_drops_gambles_before_choosing(self):
        """build_plan's QB/RB/WR/TE step is chosen from reasoned rows only: a gamble never reaches plan_top."""
        from unittest import mock
        seen = []

        class Chosen(Exception):
            pass

        def top(rows, imp_of=None):
            seen.extend(r["player_id"] for r in rows)
            raise Chosen

        g = {**_row("bench", name="Gus Gamble"), "player_id": "1", "add_reason": dict(waivers.GAMBLE)}
        s = {**_row("starter now", replaces_now=["X Y"]), "player_id": "2",
             "add_reason": {"kind": "start_now", "text": "Starts at WR over Y", "to": "to start over Y"}}
        with mock.patch.object(waivers, "plan_top", side_effect=top):
            with self.assertRaises(Chosen):
                waivers.build_plan({"faab_left": 100, "final_week": True}, [], [g, s], {})
        self.assertEqual(seen, ["2"])


def _board(steps, final=True, **w):
    return {"week": 17, "generated_at": "2026-12-29T16:00:00Z", "players": [],
            "waivers": {"final_week": final, "plan": {"steps": steps}, **w}}


def _turpin_step(reason, gain_ros=0.0, cls="starter now"):
    return {"kind": "claim", "order": 1, "fallback_of": None, "bid": 1, "likely": 1,
            "add": {"id": "9", "name": "Tutu Turpin", "pos": "WR"}, "drop": {"id": "8", "name": "Jalen Price"},
            "importance": {"class": cls}, "gain_week": 2.4, "gain_ros": gain_ros, "this_week_only": True,
            "add_reason": reason}


class ClaimSuggestionReason(unittest.TestCase):
    def test_turpin_claim_leads_with_the_reason(self):
        row = _row("starter now", [_wk(17, True, ["Jaylen Waddle"])], ["Jaylen Waddle"])
        out = suggestions.waivers_plan(_board([_turpin_step(waivers.add_reason(row, final_week=True))]))
        self.assertEqual(out[0]["text"], "Claim Turpin for $1 to start over Waddle; drop Price")
        self.assertLessEqual(len(out[0]["text"]), 140)
        self.assertNotIn("slot", (out[0]["text"] + out[0]["why"]).lower())

    def test_a_switch_replaces_the_one_it_drops(self):
        """A K/DEF switch whose reason names the drop reads "to replace Bengals", never "to start over and drop"."""
        self.assertEqual(suggestions.claim_words("Claim Bills for $2", "to start over Bengals", "Bengals"),
                         "Claim Bills for $2 to replace Bengals")

    def test_after_kickoff_drops_this_weeks_reason(self):
        """Once his game kicks off he helps from next week: the later claim never says he starts over anyone now."""
        row = _row("starter now", [_wk(16, True, ["Jaylen Waddle"])], ["Jaylen Waddle"])
        st = _turpin_step(waivers.add_reason(row), gain_ros=1.2)
        st["this_week_only"] = False
        st["add"]["kickoff_utc"] = "2027-01-03T18:00:00Z"
        out = suggestions.waivers_plan(_board([st], final=False))
        self.assertEqual(out[0]["text"], "Claim Turpin for $1 to start over Waddle; drop Price")
        self.assertEqual(out[0]["after_kickoff"]["text"], "Claim Turpin for $1, drop Price")

    def test_gamble_is_never_a_claim(self):
        g = waivers.add_reason(_row("bench"))
        self.assertEqual(suggestions.waivers_plan(_board([_turpin_step(g, cls="bench")])), [])
        r = {**_row("bench"), "add_reason": g}
        r["importance"]["gain_wk"] = 3.0
        self.assertFalse(waivers.on_list(r, claim_id="9"))
        self.assertTrue(waivers.on_list({**r, "add_reason": waivers.add_reason(_row("starter now",
                                                                                     replaces_now=["X Y"]))}))


class FinalWeekWords(unittest.TestCase):
    def test_claim_and_no_move_words_say_this_week_only(self):
        row = _row("starter now", replaces_now=["Jaylen Waddle"])
        texts = []
        for x in suggestions.waivers_plan(_board([_turpin_step(waivers.add_reason(row), gain_ros=1.3)])):
            texts += [x["text"], x["why"], str(x.get("after_kickoff") or "")]
        for w_ in ({"best_unclaimed": {"name": "Tutu Turpin", "gain": 1.2, "drop": "Jalen Price"}}, {}):
            for x in suggestions.waivers_plan(_board([], **{"plan": {"steps": [], **w_}})):
                texts += [x["text"], x["why"]]
        for x in suggestions.waivers_plan(_board([], **{"plan": {"steps": [], "decided": "no_stakes"}})):
            texts += [x["text"], x["why"]]
        texts.append(waivers.gain_span(1.2, "Price", True))
        self.assertTrue(texts)
        for t in texts:
            self.assertIsNone(LATER.search(t), t)
        self.assertEqual(waivers.gain_span(1.2, "Price", False), "+1.2 a week over Price for the rest of the season")
        self.assertEqual(suggestions.gain_words(2.0, 1.0, True), ["+2.0 this week"])

    def test_final_week_from_league_settings(self):
        class Inp:
            week = 17
            league = {"settings": {"playoff_week_start": 15, "playoff_teams": 6}}
        self.assertTrue(waivers.final_week(Inp))
        Inp.week = 16
        self.assertFalse(waivers.final_week(Inp))


class FinalWeekNumbersAreThisWeeks(unittest.TestCase):
    def test_no_rest_of_season_figure_under_this_week(self):
        """A text that says "this week" prints this week's number, never the rest-of-season mean (ros, my_ros): in the
        final week the K/DEF step why and the switch advice once read "This week 12.5" for a row showing 11.5."""
        src = (Path(__file__).resolve().parents[1] / "scripts" / "waivers.py").read_text().splitlines()
        bad = [f"{i}: {ln.strip()}" for i, ln in enumerate(src, 1)
               if re.search(r"this week", ln, re.I) and re.search(r"f[\"'].*\{[^}]*\[['\"](?:my_)?ros['\"]\]", ln)]
        self.assertEqual(bad, [])


class SecondChoiceWordsAreThisWeeks(unittest.TestCase):
    """The K/DEF second choice's why is built from pieces ("{' this' if final else ' a'} week"), so the source scan
    above cannot see it: in the final week it once read "Second choice: 10.0 this week vs 8.2 for Bengals" beside
    rows showing 8.9 and 7.5 this week (Fable re-check batch A, item 4). Checked on the built text."""

    @staticmethod
    def _step(final, mine_week=7.5):
        kd = {"mine": {"id": "m1", "name": "Mine DEF", "ros": 8.2, "this_week": mine_week},
              "pivot": [{"player_id": "c2", "name": "Cand DEF", "team": "AAA", "ros": 10.0, "this_week": 8.9,
                         "my_ros": 8.2, "availability": {"status": "free_agent"},
                         "importance_pivot": {"value_dollars": 3, "suggested": 2}}],
              **({"final_week": True} if final else {})}
        pivot = {"player_id": "p1", "name": "Switch DEF"}
        piv_step = {"contest_rate": waivers.CONTEST_FALLBACK, "bid": 5, "order": 1}
        return waivers.second_choice(kd, "DEF", pivot, piv_step, [], None, 100.0, 100.0, 95)

    def test_final_week_says_this_weeks_numbers(self):
        st = self._step(True)
        self.assertIsNotNone(st)
        why = st["why"]
        self.assertIn("8.9 this week vs 7.5 for Mine DEF", why)
        self.assertNotIn("10.0", why)
        self.assertNotIn("8.2", why)
        self.assertIsNone(LATER.search(why), why)
        self.assertLessEqual(len(why), model.SAY_MAX)
        # Words only: the step's numbers are as before.
        self.assertEqual((st["this_week"], st["ros"], st["gain_week"], st["gain_ros"]), (8.9, 10.0, 1.4, 1.8))

    def test_other_weeks_keep_the_rest_of_season_words(self):
        st = self._step(False)
        self.assertEqual(st["why"], "Second choice: 10.0 a week vs 8.2 for Mine DEF. "
                                    "Costs nothing unless the Switch DEF claim loses.")

    def test_final_week_without_a_number_for_mine(self):
        why = self._step(True, mine_week=None)["why"]
        self.assertIn("8.9 this week", why)
        self.assertNotIn("10.0", why)
        self.assertNotIn("8.2", why)
        self.assertNotIn(" vs ", why)
        self.assertIsNone(LATER.search(why), why)
        self.assertLessEqual(len(why), model.SAY_MAX)
