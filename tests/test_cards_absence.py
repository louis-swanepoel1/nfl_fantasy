"""One absence rule on every card (Dec 2026, integration review of Phase 2). Offline, synthetic.

waivers.priced_ros prices a player who is ruled out once, whatever his position: returns.py's curve
where it can build a state (RB, WR, TE), else the same curve by status alone (QB, K, no id match),
counted from his team's next game when he has played this week's. model.build_board puts it on
every card; drops (as_drop), bids (lineup_entry), free-agent targets and trades (trades.ros_weekly)
read the same numbers and never scale them again. Future lineups and Coming weeks read the card's
chance of being back (ros.p_back) through one function (coming.week_absence), so they agree week
by week on who can't play.

Before: a ruled-out QB's card kept a starter's level (Watson, team 6: 14.2-15.1 a week on his card,
started in Future lineups, 10.1 in Trades), and Coming weeks counted Strange (Out after Week 12's
game, 0 on his card for Week 13) as an available TE.
"""
import json
import sys
from datetime import datetime, timezone
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import coming as C  # noqa: E402
import delivery as DLV  # noqa: E402
import fixtures  # noqa: E402
import future as F  # noqa: E402
import returns  # noqa: E402
import test_offline as TO  # noqa: E402  (module attribute only: its classes don't run here twice)
import trades  # noqa: E402
import waivers  # noqa: E402
from model import Ctx, build_board  # noqa: E402

WK = 12           # AAA ("11" QB, "10" K, "1"-"5") is on bye in Week 14
LATER = (13, 15, 16, 17)
S = fixtures.GSIS["11"]


sys.path.insert(0, str(Path(__file__).resolve().parent))  # tests/assets_skip.py
from assets_skip import needs_assets  # noqa: E402  (private assets: skip with the reason when absent)


def _values(qb_row):
    def values(pid, pos, wk):
        if pid == "11":
            return qb_row(wk)
        return TO.OneRestOfSeasonPath.value(8.0)
    return values


def _healthy_qb(wk):
    return TO.OneRestOfSeasonPath.value(17.0)


def _backup_qb(wk):
    return TO.AbsentStarterQB.backup(1.5 if wk == WK else 1.4)



def _qb_served(case):
    """The committed parameters with QB back among this week's served positions (as before 24 Dec
    2026), for the tests of the QB-in-the-hurt-state path (matrix.hurt_this_week's starter pricing,
    Coming weeks and Future lineups on his chance): the code is kept while the real table leaves QB
    out under the season rule (tests/test_hurt_last_game.py pins the real table). waivers.status_curves
    is an lru_cache over returns.load_params: cleared around the patch."""
    import waivers as _W
    p = json.loads(json.dumps(returns.load_params()))
    p["hurt_served"]["week"]["pos"]["QB"]["served"] = True
    _W.status_curves.cache_clear()
    case.addCleanup(_W.status_curves.cache_clear)
    patch = mock.patch("returns.load_params", return_value=p)
    patch.start()
    case.addCleanup(patch.stop)

def _board(statuses=None, qb_row=_healthy_qb, played=(), with_waivers=False, out_starter=None, ruled=None):
    """build_board on the fixture league in Week 12 with our model mocked (test_offline's helper).
    statuses: {pid: (status, body)}; played: pids who played this week's game (returns.Returns.played_now).
    ruled: {pid: week} whose final injury report lists him with his status (the report has ruled:
    without it a status after his last game is left over from that game, returns.HURT)."""
    statuses = statuses or {}

    def prep(inp):
        for pid, (st, body) in statuses.items():
            inp.sleeper_players[pid].update(injury_status=st, injury_body_part=body)
        for pid, week in (ruled or {}).items():
            name, pos, team = fixtures.PLAYERS[pid]
            sp = inp.sleeper_players[pid]
            inp.injuries.append({"season": str(fixtures.SEASON), "week": str(week), "team": team,
                                 "gsis_id": fixtures.GSIS[pid], "full_name": name, "position": pos,
                                 "report_primary_injury": sp.get("injury_body_part"),
                                 "report_status": sp.get("injury_status"), "practice_status": "DNP"})
    real = waivers.returns_context

    def rc(ctx, inp):
        r = real(ctx, inp)
        if r is not None:
            for pid in played:
                sp = inp.sleeper_players[pid]
                r.played_now.add((fixtures.GSIS[pid], sp["team"]))
        return r
    helper = TO.OneRestOfSeasonPath("test_ros_live_covers_every_position_rostered_or_free")
    rule = (lambda U, season, wk, gsis, team: gsis == S) if out_starter is None else (lambda *a: out_starter)
    with mock.patch("model.qb_out_starter", side_effect=rule), mock.patch.object(waivers, "returns_context", rc):
        b, ctx, by = helper.build(_values(qb_row), week=WK, prep=prep, with_waivers=with_waivers)
        inp = ctx.inp
        tw = {}
        with mock.patch("qb_proj.projector_for", return_value=TO.OneRestOfSeasonPath.Proj()):
            ret = waivers.shared_returns(ctx, inp)
            for pid in ("11", "1", "4", "5", "9", "10"):
                tw[pid] = trades.ros_weekly(ctx, inp, pid, inp.sleeper_players[pid], ret)
            live = {pid: ctx.ros_live(pid) for pid in ("11", "1", "4", "5", "6", "9", "10")}
    raw = {pid: r["weekly"] for pid, r in live.items()}
    ctx.live_test = live
    return b, ctx, by, tw, raw


def _games(raw):
    """{week: his team's game number after this week} (a bye is not a game)."""
    out, j = {}, 0
    for w in sorted(raw):
        if w > WK and raw[w] is not None:
            j += 1
            out[w] = j
    return out


def _later(weekly):
    return {w: weekly.get(w, weekly.get(str(w))) for w in LATER}


def _close(test, a, b, msg=None):
    test.assertEqual(set(a), set(b), msg)
    for w in a:
        if a[w] is None or b[w] is None:
            test.assertEqual(a[w], b[w], msg)
        else:
            test.assertAlmostEqual(a[w], b[w], delta=0.011, msg=f"{msg} week {w}")


class EveryCardIsPricedOnce(unittest.TestCase):

    def test_a_ruled_out_starting_qb_is_discounted_on_his_card_as_in_trades(self):
        b, ctx, by, tw, raw = _board({"11": ("Out", "Knee")}, qb_row=_backup_qb)
        qb = by["11"]
        self.assertTrue(qb["ros"]["healthy_anchor"])                       # a starter's level, before availability
        self.assertEqual(qb["ros"]["absence_rule"]["source"], "status_curve")
        starter = raw["11"]
        self.assertEqual(_later(starter), {13: 18.0, 15: 20.0, 16: 22.0, 17: 18.0})
        # Each later week: his starter level x the chance an Out player is back by that game.
        for w, j in _games(starter).items():
            self.assertAlmostEqual(qb["ros"]["weekly"][w], starter[w] * waivers.absent_share("Out", j), delta=0.011)
            self.assertEqual(qb["ros"]["p_back"][w], round(waivers.absent_share("Out", j), 2))
        self.assertLess(qb["ros"]["value"], qb["ros"]["before_returns"])
        # The same weeks as trades, bids and drops: one rule, applied once.
        _close(self, _later(qb["ros"]["weekly"]), _later(tw["11"]), "card vs trades")
        bid = waivers.lineup_entry(qb, WK, waivers.team_byes(ctx, WK))["weekly"]
        _close(self, _later(qb["ros"]["weekly"]), _later(bid), "card vs bids")
        self.assertIs(waivers.as_drop(ctx, qb, WK), qb)
        self.assertTrue(any(f["code"] == "absent" for f in qb["flags"]))

    def test_a_qb_on_a_reserve_list_is_0_later_on_his_card_and_in_trades(self):
        b, ctx, by, tw, raw = _board({"11": ("IR", "Knee")}, qb_row=_backup_qb)
        qb = by["11"]
        self.assertEqual(_later(qb["ros"]["weekly"]), {w: 0.0 for w in LATER})
        self.assertEqual(_later(tw["11"]), {w: 0.0 for w in LATER})
        self.assertGreater(qb["ros"]["before_returns"], 0)

    def test_healthy_players_are_untouched(self):
        b, ctx, by, tw, raw = _board()
        for pid in ("11", "5", "1", "4", "10", "6"):                         # QB, RB, WR, TE, K, a Questionable WR
            ros = by[pid]["ros"]
            self.assertFalse(waivers.is_priced(ros), by[pid]["name"])
            self.assertEqual(fixtures.if_plays_ros(ros), ctx.live_test[pid], by[pid]["name"])   # if he plays
            self.assertEqual(ros, waivers.delivered(None, ctx.live_test[pid], by[pid]["pos"], WK), by[pid]["name"])
            self.assertFalse(any(f["code"] in ("absent", "returns") for f in by[pid]["flags"]), pid)
        self.assertEqual(_later(by["11"]["ros"]["weekly"]), _later(tw["11"]))

    @needs_assets("data/returns_params.json")
    def test_an_absent_receiver_with_a_return_state_is_scaled_once(self):
        b, ctx, by, tw, raw = _board(with_waivers=True)                    # "9": WR, Out, knee (fixture)
        card = by["9"]
        self.assertEqual(card["ros"]["absence_rule"]["source"], "own_curve")
        back = card["ros"]["p_back"]
        for w in LATER:
            self.assertAlmostEqual(card["ros"]["weekly"][w], raw["9"][w] * back[w], delta=0.06 + 0.006 * raw["9"][w])
        _close(self, _later(card["ros"]["weekly"]), _later(tw["9"]), "card vs trades")
        bid = waivers.lineup_entry(card, WK, waivers.team_byes(ctx, WK))["weekly"]
        _close(self, _later(card["ros"]["weekly"]), _later(bid), "card vs bids")
        self.assertIs(waivers.as_drop(ctx, card, WK), card)
        self.assertIs(waivers.price_card(ctx, waivers.shared_returns(ctx), card, WK), card)   # never twice
        rows = {r["player_id"]: r for r in b["waivers"]["drop_candidates"]}
        if "9" in rows:
            self.assertEqual(rows["9"]["ros"], card["ros"]["value"])

    @needs_assets("data/returns_params.json")
    def test_no_return_state_gets_the_status_curve_once(self):
        """An RB/WR/TE returns.py can build no state for (no id match): the curve by status once the
        week's report has ruled him out; before it rules, the hurt reading by status (this game by
        the family, later games by that same status curve, never under it)."""
        real = returns.Returns.adjust

        def adjust(self, prof, k=1.0):
            return None if prof.get("gsis") == fixtures.GSIS["9"] else real(self, prof, k)
        family = returns.ReturnModel(returns.load_params()).curve(
            {"status": returns.HURT, "missed": 0, "ir_served": 0, "pos": "WR", "body": "knee"})
        for ruled, share in (({"9": WK}, lambda j: waivers.absent_share("Out", j)),
                             (None, lambda j: max(family[0], waivers.absent_share("Out", j)))):
            with mock.patch.object(returns.Returns, "adjust", adjust):
                b, ctx, by, tw, raw = _board(with_waivers=True, ruled=ruled)
            card = by["9"]
            self.assertEqual(card["ros"]["absence_rule"]["source"], "status_curve")
            self.assertEqual(bool(card["ros"]["absence_rule"].get("hurt")), ruled is None)
            for w, j in _games(raw["9"]).items():
                self.assertAlmostEqual(card["ros"]["weekly"][w], raw["9"][w] * share(j), delta=0.011, msg=(ruled, w))
            _close(self, _later(card["ros"]["weekly"]), _later(tw["9"]), "card vs trades")
            bid = waivers.lineup_entry(card, WK, waivers.team_byes(ctx, WK))["weekly"]
            _close(self, _later(card["ros"]["weekly"]), _later(bid), "card vs bids")

    def test_an_out_kicker_is_priced_by_status(self):
        b, ctx, by, tw, raw = _board({"10": ("Out", "Hamstring")})
        k = by["10"]
        self.assertEqual(k["ros"]["absence_rule"]["source"], "status_curve")
        for w, j in _games(raw["10"]).items():
            if raw["10"][w] is not None:
                self.assertAlmostEqual(k["ros"]["weekly"][w], raw["10"][w] * waivers.absent_share("Out", j), delta=0.011)
        _close(self, _later(k["ros"]["weekly"]), _later(tw["10"]), "K card vs trades")

    @needs_assets("data/returns_params.json")
    def test_a_status_after_his_game_is_about_the_next_one(self):
        """He played this week's game and is ruled out now: his team's next game is game 0, as
        returns.py reads it (so a QB and a receiver in the same spot get the same Week 13)."""
        _qb_served(self)                    # QB is not served by the real table (season rule, 24 Dec 2026)
        b, ctx, by, tw, raw = _board({"11": ("Out", "Knee"), "1": ("Out", "Concussion")}, qb_row=_backup_qb,
                                     played=("11", "1"))
        for pid in ("11", "1"):
            self.assertEqual(by[pid]["ros"]["p_back"][WK], 1.0, pid)
        model = returns.ReturnModel(returns.load_params())
        # A knee, before the Week 13 report: a status left over from the game is not a ruling, for any
        # injury (returns.HURT). Week 13 by the family's game 0; the weeks after by the Out curve,
        # never under it (the later-weeks set is concussions: returns.HurtServed).
        p0 = model.curve({"status": returns.HURT, "missed": 0, "ir_served": 0, "pos": "QB", "body": "knee"})[0]
        self.assertGreater(p0, 0.2)
        self.assertEqual(by["11"]["ros"]["p_back"][13], round(p0, 2))
        self.assertAlmostEqual(by["11"]["ros"]["weekly"][13], raw["11"][13] * p0, delta=0.011)
        self.assertAlmostEqual(by["11"]["ros"]["weekly"][15],
                               raw["11"][15] * max(p0, waivers.absent_share("Out", 1)), delta=0.011)
        # Once the Week 13 report rules him out: Week 13 is 0 and the Out curve prices the rest.
        ruled = _board({"11": ("Out", "Knee")}, qb_row=_backup_qb, played=("11",), ruled={"11": 13})[2]["11"]["ros"]
        self.assertEqual((ruled["weekly"][13], ruled["p_back"][13]), (0.0, 0.0))
        self.assertAlmostEqual(ruled["weekly"][15], raw["11"][15] * waivers.absent_share("Out", 1), delta=0.011)
        self.assertNotIn("hurt", ruled["absence_rule"])
        # A concussion (Strange's case), before the Week 13 report: the same family
        # (tests/test_hurt_last_game.py), whose game 0 is Week 13, and its curve for the weeks after.
        hurt = returns.served_curve(model, {"status": returns.HURT, "missed": 0, "ir_served": 0, "pos": "WR",
                                            "body": "concussion"})
        self.assertGreater(hurt[0], 0.1)
        self.assertEqual(by["1"]["ros"]["p_back"][13], round(hurt[0], 2))
        self.assertEqual(by["1"]["ros"]["absence_rule"]["hurt"]["week"], WK)


class _StubCtx:
    """The parts of model.Ctx priced_ros reads: our model's values (live_values) and a profile."""
    def __init__(self, this):
        self.matrix_values = {"7": this}

    def live_values(self, pid, team):
        return self.matrix_values.get(pid), None, None

    def profile(self, pid, sp):
        return {"pos": sp["position"], "team": sp["team"]}


class ThisWeekIsMeanTimesChanceOfPlaying(unittest.TestCase):
    """A priced card's this-week entry is our mean x his chance of playing, whatever the curve did
    to it (waivers.priced_ros, step 3): a fill-in whose role the curve shrinks as his starter
    returns, or a player on his own curve, keeps this week's number from our model, which already
    knows this week's news (the curve prices the weeks after)."""
    RAW = {"value": 10.0, "playoff_avg": 10.0, "byes": [], "weekly": {12: 10.0, 13: 10.0, 14: 10.0, 15: 10.0}}
    SP = {"position": "RB", "team": "AAA", "full_name": "Fill In"}
    THIS = {"healthy": 9.0, "mean": 9.5, "p_play": 0.8, "value": 7.0, "base": 9.0}

    def _priced(self, adjusted, this_week=None):
        ctx = _StubCtx(self.THIS)
        ret = mock.Mock(played_now=set())
        with mock.patch.object(waivers, "returns_adjust", return_value=(adjusted, "a note")):
            return waivers.priced_ros(ctx, ret, "7", self.SP, self.RAW, 12, this_week=this_week)

    def test_a_fill_in_keeps_our_this_week(self):
        shrunk = {**self.RAW, "weekly": {12: 6.0, 13: 5.0, 14: 4.0, 15: 4.0}, "share_factor": 0.4}
        out = self._priced(shrunk)
        self.assertEqual(out["absence_rule"]["source"], "teammate_return")
        self.assertEqual(out["weekly"][12], round(9.5 * 0.8, 2))          # not the curve's 6.0
        self.assertEqual({w: out["weekly_if_plays"][w] for w in (13, 14, 15)}, {13: 5.0, 14: 4.0, 15: 4.0})
        # A fill-in is a healthy player: his later weeks are delivered, once, and nothing marks him absent.
        self.assertEqual({w: out["weekly"][w] for w in (13, 14, 15)}, {13: round(5.0 * DLV.delivery("RB", 1), 2), 14: round(4.0 * DLV.delivery("RB", 2), 2),
                          15: round(4.0 * DLV.delivery("RB", 3), 2)})
        self.assertNotIn("p_back", out)
        self.assertEqual(out["value"], Ctx.ros(None, out["weekly"])["value"])   # the summary follows

    def test_his_own_curve_keeps_our_this_week(self):
        own = {**self.RAW, "weekly": {12: 0.0, 13: 2.5, 14: 5.0, 15: 7.0}, "p_back": {12: 0.0, 13: 0.25, 14: 0.5, 15: 0.7}}
        out = self._priced(own, this_week=1.234)
        self.assertEqual(out["absence_rule"]["source"], "own_curve")
        self.assertEqual(out["weekly"][12], 1.23)
        self.assertEqual(out["weekly"][13], 2.5)


class OneThisWeekPerTarget(unittest.TestCase):
    """A free-agent target's this week is the number his card would show (Ctx.live_values: the value
    known before kickoff once his game has kicked off), the same source as his priced rest of
    season's this week, so one target never carries two this-week numbers."""

    def test_a_free_agent_on_a_locked_team_keeps_the_pre_kickoff_value(self):
        late = datetime(2026, 10, 12, 4, 0, tzinfo=timezone.utc)    # BBB @ AAA played Sunday
        wk = fixtures.WEEK
        v = TO.OneRestOfSeasonPath.value

        def values(pid, pos, w):   # today's: hurt in the game
            if pos == "QB":
                return v(2.0 if w == wk else 21.0)
            # Free agents ("20"+) a little better later: my drop is priced by a return curve, which the
            # delivery factor never touches, so a level free agent no longer clears him (Dec 2026).
            # The other free agents weak (3): DropCost floors each spot at the 4th-best free agent, so
            # with every free agent at 13 none could beat the floor, and a row lists only when he'd
            # play for me (owner, 11 Dec 2026).
            later = 13.0 if pid == "20" else 3.0 if pid.isdigit() and int(pid) >= 20 else 11.0
            return v(1.0 if w == wk else later, neutral=3.0) if pos in ("RB", "WR", "TE") else None
        pre = {pid: v(6.5, neutral=5.0) for pid in fixtures.PLAYERS}
        helper = TO.OneRestOfSeasonPath("test_locked_team_keeps_the_pre_kickoff_value_this_week")
        b, ctx, by = helper.build(values, now=late, pregame=pre, with_waivers=True)
        rows = {r["player_id"]: r for r in b["waivers"]["targets"]}
        locked = [pid for pid in rows if ctx.inp.sleeper_players[pid]["team"] in ctx.locked_teams]
        self.assertTrue(locked)
        for pid in locked:
            self.assertEqual(rows[pid]["this_week"], 6.5, pid)                  # not today's 1.0
            self.assertEqual(rows[pid]["this_week"], ctx.ros_live(pid)["weekly"][wk], pid)
        drops = {r["player_id"]: r for r in b["waivers"]["drop_candidates"]}
        for pid, r in drops.items():          # my players whose game has kicked off show no this-week number
            if by[pid]["team"] in ctx.locked_teams:   # (week timing audit D5): the first week that counts
                self.assertIsNone(r["this_week"], pid)
                self.assertTrue(r["this_week_played"], pid)
                self.assertEqual(r["value_from_week"], wk + 1, pid)


class ThisWeekHealthy(unittest.TestCase):
    """Owner, 3 Dec 2026 ("Show healthy number with asterisk"): a waiver row's This week tile shows a
    player in doubt's number if he plays. waivers.this_week_healthy reads it from the matrix row."""

    def test_only_a_chance_between_0_and_1_gives_a_healthy_number(self):
        self.assertEqual(waivers.this_week_healthy({"healthy": 8.44, "p_play": 0.72, "value": 6.08}), 8.4)
        for t in (None, {}, {"healthy": 8.44, "p_play": 1.0}, {"healthy": 8.44, "p_play": 0.0},
                  {"healthy": 8.44}, {"p_play": 0.5}):
            self.assertIsNone(waivers.this_week_healthy(t), t)


class TwoPlayersOneSurname(unittest.TestCase):
    def test_a_shared_surname_keeps_full_names(self):
        self.assertEqual(F.shorts(["Malik Washington", "Darnell Washington", "Tee Higgins"]),
                         ["Malik Washington", "Darnell Washington", "Higgins"])
        self.assertEqual(F.shorts(["Marvin Harrison Jr.", "Tee Higgins"]), ["Harrison", "Higgins"])

    def test_the_shared_last_name_rule(self):
        """Future lineups reads suggestions.last_name: never "Brown" for St. Brown or "Noy" for Van Noy."""
        for name, want in (("Amon-Ra St. Brown", "St. Brown"), ("Kyle Van Noy", "Van Noy"),
                           ("Travis Etienne Jr.", "Etienne"), ("Van Jefferson", "Jefferson"), (None, "")):
            self.assertEqual(F.short(name), want, name)
        self.assertEqual(F.shorts(["Amon-Ra St. Brown", "Kyle Van Noy", "Travis Etienne Jr."]),
                         ["St. Brown", "Van Noy", "Etienne"])
        self.assertEqual(F.shorts(["Malik Washington", "Darnell Washington"]),
                         ["Malik Washington", "Darnell Washington"])
        bench = [{"id": "a", "name": "Malik Washington", "pos": "WR", "out": "out"},
                 {"id": "b", "name": "Darnell Washington", "pos": "TE", "out": "IR"}]
        lineup = [{"slot": "FLEX", "id": None, "name": None, "pos": None, "proj": 0.0}]
        hole = F.suggestions(13, lineup, bench, set(), None, [])[0]
        self.assertIn("Malik Washington (out) and Darnell Washington (IR) can't play", hole["why"])


class CardHook(unittest.TestCase):
    """model.build_board prices every card once: Ctx.ros_live's weeks through ros_priced, and a card
    Ctx.ros_live has no weeks for keeps its own fallback weeks under the same rule and status."""

    def test_a_card_with_no_live_weeks_is_still_priced(self):
        real = waivers.ros_priced

        def ros_priced(ctx, inp, pid, sp, ret=None):        # Ctx.ros_live had no weeks for him
            return None if pid == "9" else real(ctx, inp, pid, sp, ret)
        with mock.patch.object(waivers, "ros_priced", ros_priced):
            b = build_board(fixtures.inputs())                                # "9": WR, Out, knee (fixture)
        card = next(p for p in b["players"] if p["id"] == "9")
        self.assertTrue(waivers.is_priced(card["ros"]))
        self.assertLess(card["ros"]["value"], card["ros"]["before_returns"])

    def test_the_rule_flag_follows_the_injury_flag(self):
        b, ctx, by, tw, raw = _board({"11": ("Out", "Knee")}, qb_row=_backup_qb)
        for pid in ("11", "9"):
            codes = [f["code"] for f in by[pid]["flags"]]
            rule = next(c for c in codes if c in ("absent", "returns"))
            self.assertLess(codes.index("injury"), codes.index(rule), pid)

    def test_no_flag_when_he_was_worth_nothing_before_the_rule(self):
        self.assertIsNone(waivers.card_flag({"before_returns": 0.0,
                                             "absence_rule": {"source": "status_curve", "note": "IR ..."}}))
        self.assertEqual(waivers.card_flag({"before_returns": 3.0,
                                            "absence_rule": {"source": "status_curve", "note": "IR ..."}})["code"],
                         "absent")


def _unavailable(b):
    """{week: (names Coming weeks counts missing, names Future lineups says are out)} after this week."""
    now = b["week"]
    rows = [r for r in b["byes"]["rows"] if r["pos"] in C.BASE]
    out = {}
    cw = {x["week"]: x for x in b["coming"]["weeks"]}
    for fw in b["future"]["weeks"]:
        w = fw["week"]
        if w not in cw:
            continue
        avail = {}
        for pos in C.BASE:
            avail[pos] = set()
        # coming.positions holds only counts: rebuild who is available the way coming_block does
        players = {p["id"]: p for p in b["players"]}
        i = b["byes"]["weeks"].index(w)
        # Missing = a certain absence (coming.classify); a chance of playing keeps him a body.
        c_out = {r["name"] for r in rows
                 if C.classify(players.get(r["player_id"], {}), w, now, bool(r["cells"][i]["bye"]))[0]}
        have = {x["pos"]: x["have"] for x in cw[w]["positions"] if x["pos"] in C.BASE}
        for pos, n in have.items():
            assert n == sum(1 for r in rows if r["pos"] == pos and r["name"] not in c_out), (w, pos)
        f_out = {q["name"] for q in fw["lineup"] + fw["bench"]
                 if q.get("id") and q.get("out") and q["out"] != "no projection"}
        # "no projection" is a data gap, not an absence: Future can't rank him (no number), Coming
        # counts the body. It shows up only for a card with no weeks at all (fixture: a QB with no
        # model row); say so, so a real absence never hides behind the label.
        for q in fw["lineup"] + fw["bench"]:
            if q.get("id") and q.get("out") == "no projection":
                ros = players.get(q["id"], {}).get("ros") or {}
                assert not ros.get("p_back") and not (ros.get("weekly") or {}), (w, q["name"])
        out[w] = (c_out, f_out)
    return out


class FutureAndComingReadTheCard(unittest.TestCase):

    @needs_assets("data/returns_params.json")
    def test_future_does_not_start_a_qb_his_card_prices_at_0(self):
        """Ruled out of Week 13 by its report after playing Week 12: priced at 0 and not started."""
        b, ctx, by, tw, raw = _board({"11": ("Out", "Knee")}, qb_row=_backup_qb, played=("11",), ruled={"11": 13})
        self.assertEqual(by["11"]["ros"]["weekly"][13], 0.0)
        w13 = next(x for x in b["future"]["weeks"] if x["week"] == 13)
        qb_slot = next(l for l in w13["lineup"] if l["slot"] == "QB")
        self.assertNotEqual(qb_slot["id"], "11")
        me = next(q for q in w13["bench"] if q["id"] == "11")
        self.assertEqual(me["out"], "out")
        self.assertTrue(any(s["kind"] == "hole" and "Kilo (out)" in s["why"] for s in w13["suggestions"]))
        # Week 15: a chance of being back, so he is never "out": he competes on his priced number
        # (chance x value, as his card has it), and under even odds he is in doubt, with the chance.
        w15 = next(x for x in b["future"]["weeks"] if x["week"] == 15)
        q = next(q for q in w15["lineup"] + w15["bench"] if q["id"] == "11")
        self.assertIsNone(q["out"])
        self.assertAlmostEqual(q["proj"], round(by["11"]["ros"]["weekly"][15], 1), delta=0.051)
        self.assertGreater(q["proj"], 0.0)
        if by["11"]["ros"]["p_back"][15] < C.P_BACK_AVAILABLE:
            self.assertRegex(q["doubt"], r"^Out: \d+% back by Week 15$")
        best = max((x for x in w15["lineup"] + w15["bench"] if x["pos"] == "QB" and not x.get("out")),
                   key=lambda x: x["proj"])
        self.assertEqual(next(l for l in w15["lineup"] if l["slot"] == "QB")["id"], best["id"])
        coming13 = next(x for x in b["coming"]["weeks"] if x["week"] == 13)
        self.assertEqual(next(x for x in coming13["positions"] if x["pos"] == "QB")["have"], 0)

    @needs_assets("data/returns_params.json")
    def test_a_qb_likelier_out_than_in_competes_on_his_priced_number(self):
        """The same QB before the Week 13 report rules (hurt in Week 12's game, any injury): his
        Week 13 is priced by his chance (value x chance, not 0, not priced twice). He competes for the
        QB slot on that number, like This week; starting, he is "in doubt" with his chance in both
        views, and Coming weeks counts him as a body, not a need (Dec 2026: Loveland, 46%, started
        this week but was a need in Coming weeks)."""
        _qb_served(self)                    # QB is not served by the real table (season rule, 24 Dec 2026)
        b, ctx, by, tw, raw = _board({"11": ("Out", "Knee")}, qb_row=_backup_qb, played=("11",))
        ros = by["11"]["ros"]
        p13 = ros["p_back"][13]
        self.assertTrue(0.2 < p13 < C.P_BACK_AVAILABLE, p13)
        self.assertAlmostEqual(ros["weekly"][13], raw["11"][13] * p13, delta=0.1)
        w13 = next(x for x in b["future"]["weeks"] if x["week"] == 13)
        me = next(q for q in w13["lineup"] + w13["bench"] if q["id"] == "11")
        self.assertIsNone(me["out"])
        self.assertAlmostEqual(me["mean"], round(ros["weekly"][13], 1), delta=0.051)   # chance x value, once (sums)
        # Shown and picked on This week's basis (week_value, owner 14 Dec 2026): his median as the starter x the chance
        sh = by["11"]["weeks_shown"][13]
        self.assertEqual(me["proj"], sh["v"])
        self.assertEqual((sh["pp"], sh["v"]), (p13, round(sh["h"] * p13, 1)))
        self.assertGreater(sh["h"], 3.0)                    # the starter's level, never his backup row's
        why = f"Hurt in Week 12 (knee): {round(100 * p13)}% to play Week 13"
        self.assertEqual(me["doubt"], why)
        qb = next(l for l in w13["lineup"] if l["slot"] == "QB")
        other = max((q["proj"] for q in w13["lineup"] + w13["bench"] if q["pos"] == "QB" and q["id"] != "11"
                     and not q.get("out")), default=0.0)
        self.assertEqual(qb["id"] == "11", me["proj"] > other)
        coming13 = next(x for x in b["coming"]["weeks"] if x["week"] == 13)
        qbs = next(x for x in coming13["positions"] if x["pos"] == "QB")
        self.assertGreaterEqual(qbs["have"], 1)
        self.assertNotEqual(qbs["state"], "short")
        self.assertNotIn(f"{me['name']} ({why})", [f"{m['name']} ({m['why']})" for m in coming13["missing"]])
        if qb["id"] == "11":
            self.assertIn(f"In doubt: {F.short(me['name'])} (QB, {round(100 * p13)}% to play Week 13)", coming13["text"])
        else:
            self.assertNotIn(why, coming13["text"])

    def test_a_partial_chance_counts_as_a_doubtful_body(self):
        p = {"ros": {"p_back": {13: 0.0, 14: 0.24, 15: 0.5, 16: 0.66}}}
        self.assertEqual(C.P_BACK_AVAILABLE, 0.5)
        self.assertEqual(C.week_absence(p, 13), "out")
        self.assertEqual(C.week_absence(p, 14), "Out: 24% back by Week 14")
        self.assertIsNone(C.week_absence(p, 15))
        self.assertIsNone(C.week_absence(p, 16))
        self.assertIsNone(C.week_absence({"ros": {}}, 13))
        js = json.loads(json.dumps(p))                                     # str keys
        self.assertEqual([C.week_absence(js, w) for w in (13, 14, 15)], [C.week_absence(p, w) for w in (13, 14, 15)])

    def test_they_agree_on_the_fixture_board(self):
        b = build_board(fixtures.inputs())                                  # "9" Out on my bench
        seen = _unavailable(b)
        self.assertTrue(seen)
        for w, (c_out, f_out) in seen.items():
            self.assertEqual(c_out, f_out, w)
        nine = next(p for p in b["players"] if p["id"] == "9")
        first = min(seen)
        # The curve gives him a chance next week (about a quarter): a body in both views, never zeroed.
        self.assertGreater(nine["ros"]["p_back"][first], 0.005)
        self.assertNotIn(nine["name"], seen[first][0])
        self.assertNotIn(nine["name"], seen[first][1])
        fw = next(x for x in b["future"]["weeks"] if x["week"] == first)
        q = next(q for q in fw["lineup"] + fw["bench"] if q["id"] == "9")
        self.assertAlmostEqual(q["proj"], round(nine["ros"]["weekly"][first], 1), delta=0.051)
        self.assertGreater(q["proj"], 0.0)

    @needs_assets("data/returns_params.json")
    def test_they_agree_when_a_starter_is_ruled_out_after_playing(self):
        _qb_served(self)                    # QB is not served by the real table (season rule, 24 Dec 2026)
        b, ctx, by, tw, raw = _board({"11": ("Out", "Knee"), "1": ("Out", "Concussion")}, qb_row=_backup_qb,
                                     played=("11", "1"))
        seen = _unavailable(b)
        for w, (c_out, f_out) in seen.items():
            self.assertEqual(c_out, f_out, w)
        # Strange's case, before the Week 13 report rules: a chance of playing, so in doubt in both
        # views, not missing (and not out).
        for pid in ("1", "11"):
            self.assertNotIn(by[pid]["name"], seen[13][0])
            self.assertNotIn(by[pid]["name"], seen[13][1])
        c13 = next(x for x in b["coming"]["weeks"] if x["week"] == 13)
        f13 = next(x for x in b["future"]["weeks"] if x["week"] == 13)
        why = f"Hurt in Week 12 (concussion): {round(100 * by['1']['ros']['p_back'][13])}% to play Week 13"
        one = next(q for q in f13["lineup"] + f13["bench"] if q["id"] == "1")
        self.assertEqual(one["doubt"], why)
        # Named in Coming weeks exactly when that week's lineup starts him, and never as a need.
        named = f"{F.short(by['1']['name'])} ({by['1']['pos']}, {round(100 * by['1']['ros']['p_back'][13])}% to play Week 13)"
        self.assertEqual(named in c13["text"], any(l["id"] == "1" for l in f13["lineup"]))
        self.assertEqual([m["why"] for m in c13["doubt"] if m["name"] == by["1"]["name"]],
                         [why] if any(l["id"] == "1" for l in f13["lineup"]) else [])
        self.assertNotIn(by["1"]["name"], [m["name"] for m in c13["missing"]])

    def test_json_round_trip_gives_the_same_answers(self):
        b, ctx, by, tw, raw = _board({"11": ("Out", "Knee"), "1": ("Out", "Concussion")}, qb_row=_backup_qb,
                                     played=("11", "1"))
        js = json.loads(json.dumps(b, default=str))
        self.assertEqual(json.loads(json.dumps(F.future_block(js), default=str)),
                         json.loads(json.dumps(b["future"], default=str)))
        self.assertEqual(json.loads(json.dumps(C.coming_block(js))), json.loads(json.dumps(b["coming"])))
        self.assertEqual(_unavailable(js), _unavailable(b))


import suggestions as _SG  # noqa: E402


class PlayoffScheduleIgnoresReturns(unittest.TestCase):
    """A card priced for an absence (ros.absence_rule) rises as he returns, not with his schedule:
    byes_playoffs never calls that a playoff schedule (team 6: 'favours Watson (+55%)')."""

    def board(self, rule):
        flat = {w: 10.0 for w in range(13, 18)}
        rising = {13: 0.0, 14: 3.5, 15: 7.3, 16: 10.0, 17: 11.8}
        ros = {"weekly": rising, **({"absence_rule": {"source": "status_curve", "note": "x"}} if rule else {})}
        players = [{"id": "w", "name": "Dee Watson", "ros": ros},
                   {"id": "a", "name": "Anne Able", "ros": {"weekly": flat}},
                   {"id": "b", "name": "Bob Baker", "ros": {"weekly": {**flat, 15: 11.0, 16: 11.0, 17: 11.0}}}]
        return {"byes": {"rows": [1]}, "lineup": [{"player_id": p["id"]} for p in players], "players": players}

    def test_a_returning_player_is_not_a_playoff_schedule(self):
        out = _SG.byes_playoffs(self.board(rule=True))
        self.assertFalse(any("Watson" in x["text"] for x in out), out)
        self.assertTrue(any("Baker" in x["text"] for x in out), out)

    def test_an_unpriced_card_still_counts(self):
        self.assertTrue(any("Watson" in x["text"] for x in _SG.byes_playoffs(self.board(rule=False))))

if __name__ == "__main__":
    unittest.main()
