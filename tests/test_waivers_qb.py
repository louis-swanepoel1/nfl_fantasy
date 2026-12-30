"""Free-agent QBs on Waivers (BACKLOG M4; rule 8: "A target is any free agent who raises my lineup's
expected points", no position limit). A free-agent QB is valued as every QB card (Ctx.ros_live ->
model.qb_ros, then the absence rule), paired with the drop the best lineup misses least
(waivers.DropCost, my QBs a drop for any add: owner, 11 Dec), bid on by the same rule (bid_value via
importance) and this week read by the planner (model.week_planner). A QB who doesn't raise my
lineup's expected points is not a target, and an unvalued QB is never one (model._keep_qbs).

The fixture board has no decision matrix, so QBs carry no value there: each test gives my QB ("11")
and the free-agent QB ("24") their numbers at the door of waivers.build (the cards the planner
reads too) and through Ctx.ros_live, the one rest-of-season method."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
sys.path.insert(0, os.path.dirname(__file__))
import fixtures  # noqa: E402
import model  # noqa: E402
import delivery  # noqa: E402
import waivers  # noqa: E402
import line_estimate  # noqa: E402
from model import LAST_REG_WEEK  # noqa: E402

# The fixture league is fictional (AAA-DDD); with the later-week line estimate on (26 Dec 2026), its weeks
# after next read the estimate's shrunk ratings from a few synthetic games, not each side's last 8 games. Tests that pin a later-week
# ranking on those lines read the estimate off; tests.test_line_estimate covers it on.
LINE_ESTIMATE_OFF = mock.patch.object(line_estimate, "load_switch",
                                      lambda path=None: dict.fromkeys(line_estimate.READERS, False))

FA_QB = "24"
MY_QB = "11"


def flat(v, wk, first=None):
    """{week: v} from wk to the last regular week; `first` weeks before it are 0 (out)."""
    return {w: (0.0 if first is not None and w < first else v) for w in range(wk, LAST_REG_WEEK + 1)}


POOL_QBS = {"26": 9.0, "27": 8.0, "28": 7.0}   # the rest of the waiver QBs: the 4th best is 7


def board(my_qb=20.0, fa_qb=18.0, my_out=False, fa_valued=True, my_backup=None, full=False,
          my_unvalued=False, no_qb=False, pool=None, spy=None, doubt=None, max_subs=None, skill=None,
          my_later=None, my_weeks=None, keepers=(), future=None, values=None, statuses=None):
    """The fixture board's waivers with a free-agent QB. my_qb: my QB's points a week (0 this week
    and later weeks while my_out: ruled out, no return in sight); fa_qb: the free agent's.
    my_backup: points a week of a second QB of mine on the bench ("25"), or None.
    my_unvalued: my QB (still Sleeper's starter) has no value from our model (no rest of season, no
    matrix value). no_qb: no QB on my roster. pool: {pid: points a week} for the waiver QBs (default
    POOL_QBS). spy: a list given every importance job's (pid, pos). doubt: my QB's chance to play.
    max_subs: Sleeper's AutoSubs allowance. skill: {pid: (name, pos, team, usage)} more RB/WR/TE
    free agents (fixtures.USAGE rows). my_later: my QB's points a week after this one (else my_qb).
    my_weeks: {week: points, None on a bye} over my QB's weeks. keepers: ids that are possible
    keepers (keepers.is_possible_keeper). future: {pid: keeper points} a free agent adds to my
    keepers (waivers.keeper_facts' gain). values: {pid: {week: points, None on a bye}} for any other
    player, mine or a free agent (his card and Ctx.ros_live; a free agent's this week too).
    statuses: {pid: Sleeper injury status} set before the build (None clears one)."""
    real_ros, real_build, real_imp = model.Ctx.ros_live, waivers.build, waivers.bid_value.importance
    wk = fixtures.WEEK
    pool = POOL_QBS if pool is None else pool
    mine = flat(0.0 if my_out else my_qb, wk)
    if my_later is not None:
        mine = {w: (v if w == wk else my_later) for w, v in mine.items()}
    mine.update(my_weeks or {})
    weeks = {FA_QB: flat(fa_qb, wk), MY_QB: mine, **{q: flat(v, wk) for q, v in pool.items()}}
    if my_backup is not None:
        weeks["25"] = flat(my_backup, wk)
    weeks.update({q: dict(v) for q, v in (values or {}).items()})

    def ros_live(self, pid, sp=None, wk_=None):
        w0 = self.inp.week if wk_ is None else wk_
        if pid in weeks:
            if (pid == FA_QB and not fa_valued) or (pid == MY_QB and my_unvalued):
                return None
            wkly = {w: v for w, v in weeks[pid].items() if w >= w0}
            return {**self.ros(wkly), "weekly": wkly, "byes": []}
        return real_ros(self, pid, sp, wk_)

    def build(ctx, km, dm, players, starters, inp):
        mv = dict(getattr(ctx, "matrix_values", None) or {})
        if fa_valued:
            mv[FA_QB] = {"value": fa_qb, "mean": fa_qb, "healthy": fa_qb, "base": fa_qb, "p_play": 1.0}
        for q, v in pool.items():
            mv[q] = {"value": v, "mean": v, "healthy": v, "base": v, "p_play": 1.0}
        for q, v in (values or {}).items():
            if q not in fixtures.MY_ROSTER:
                x = v.get(wk) or 0.0
                mv[q] = {"value": x, "mean": x, "healthy": x, "base": x, "p_play": 1.0}
        ctx.matrix_values = mv
        for p in players:
            if p["id"] not in weeks or (p["pos"] != "QB" and p["id"] not in (values or {})):
                continue
            if p["id"] == MY_QB and my_unvalued:
                p.update(ros=None, matrix=None, exp_pts=None, mean_pts=None, healthy_pts=None)
                continue
            v = weeks[p["id"]][wk] or 0.0
            p.update(exp_pts=v, mean_pts=v if not my_out or p["id"] != MY_QB else my_qb,
                     healthy_pts=my_qb if p["id"] == MY_QB else v, p_play=0.0 if (my_out and p["id"] == MY_QB) else 1.0,
                     matrix={"value": v})
            wkly = dict(weeks[p["id"]])
            p["ros"] = {**ctx.ros(wkly), "weekly": wkly, "byes": [], "absence_rule": {"source": "test"}}
            if my_out and p["id"] == MY_QB:
                p["injury"] = {**(p.get("injury") or {}), "status": "IR"}
            if doubt is not None and p["id"] == MY_QB:
                p.update(p_play=doubt, exp_pts=doubt * my_qb, in_doubt=True)
                p["injury"] = {**(p.get("injury") or {}), "status": "Questionable"}
                p["ros"]["weekly"][wk] = doubt * my_qb
        return real_build(ctx, km, dm, players, starters, inp)

    def importance(roster, cand, *a, **kw):
        if spy is not None:
            spy.append((cand["id"], cand["pos"]))
        return real_imp(roster, cand, *a, **kw)

    more = {FA_QB: ("Free Papa", "QB", "BBB"), "26": ("Pool Romeo", "QB", "CCC"),
            "27": ("Pool Sierra", "QB", "DDD"), "28": ("Pool Tango", "QB", "DDD")}
    more.update({q: (f"Pool Q{q}", "QB", "ABCD"[int(q) % 4] * 3) for q in pool if q not in more})
    roster = [p for p in fixtures.MY_ROSTER if not (no_qb and p == MY_QB)]
    if my_backup is not None:
        more["25"] = ("Backup Quebec", "QB", "CCC")
        roster.append("25")
    skill = skill or {}
    more.update({q: v[:3] for q, v in skill.items()})
    real_pk, real_kf = waivers.keepers_mod().is_possible_keeper, waivers.keeper_facts
    keepers, future = set(keepers), future or {}
    with mock.patch.object(waivers.keepers_mod(), "is_possible_keeper",
                           lambda kc, pid: pid in keepers or real_pk(kc, pid)), \
            mock.patch.object(waivers, "keeper_facts",
                              lambda kc, pid, sp: {"gain": future[pid]} if pid in future else real_kf(kc, pid, sp)), \
            mock.patch.dict(fixtures.PLAYERS, more), \
            mock.patch.dict(fixtures.USAGE, {q: v[3] for q, v in skill.items()}), \
            mock.patch.dict(fixtures.GSIS, {q: f"00-00{int(q):05d}" for q in more}), \
            mock.patch.object(fixtures, "MY_ROSTER", roster), \
            mock.patch.object(model.Ctx, "ros_live", ros_live), \
            mock.patch.object(waivers, "build", build), \
            mock.patch.object(waivers.bid_value, "importance", importance):
        inp = fixtures.inputs()
        if max_subs is not None:
            inp.league["settings"] = {**inp.league.get("settings", {}), "max_subs": max_subs}
        if doubt is not None:
            inp.sleeper_players[MY_QB].update(injury_status="Questionable")
        if my_out:
            inp.sleeper_players[MY_QB].update(injury_status="IR", injury_body_part="Knee")
        for q, st in (statuses or {}).items():
            inp.sleeper_players[q].update(injury_status=st)
        b = model.build_board(inp)
    assert not [x for x in inp.warnings if "Bid importance unavailable" in x], inp.warnings
    return b if full else b["waivers"]


def row(w, pid=FA_QB):
    return next((t for t in w["targets"] if t["player_id"] == pid), None)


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


class FreeAgentQB(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = board(my_out=True)
        cls.healthy = board()

    def test_my_qb_out_the_free_agent_qb_ranks_and_gets_a_bid(self):
        r = row(self.out)
        self.assertIsNotNone(r, [t["player_id"] for t in self.out["targets"]])
        self.assertEqual(r["pos"], "QB")
        imp = r["importance"]
        self.assertNotEqual(imp["class"], "bench")
        self.assertGreaterEqual(imp["pts_over_lineup"], waivers.MIN_GAIN)
        # The bid rule's verdict: worth $1+ to my lineup and not a skip (the fixture's free agents
        # are free adds today, so the step is "now" at no FAAB; a claim would bid imp["suggested"]).
        self.assertGreaterEqual(imp["value_dollars"], 1)
        self.assertNotEqual(imp["verdict"], "skip")
        self.assertTrue(waivers.plan_target(r))
        # He is the plan's step: an empty QB spot outweighs the WR upgrade.
        step = self.out["plan"]["steps"][0]
        self.assertEqual(step["add"]["id"], FA_QB)
        # ...and the top Best adds row (the page's first target).
        self.assertEqual(self.out["targets"][0]["player_id"], FA_QB)

    def test_my_qb_healthy_and_better_no_qb_target(self):
        self.assertEqual([t for t in self.healthy["targets"] if t["pos"] == "QB"], [])
        self.assertNotIn(FA_QB, [str((s.get("add") or {}).get("id")) for s in self.healthy["plan"]["steps"]])

    def test_the_rb_wr_te_rows_are_unchanged_by_the_qb(self):
        """The same RB/WR/TE rows, drops, gains and bids as a board built without QB targets at all
        (the code before M4: TARGET_POS = RB/WR/TE). With D2 my QBs are drops for any add, but my
        only QB starts every week, so no RB/WR/TE add drops him and the drop list does not show him."""
        with mock.patch.object(waivers, "TARGET_POS", waivers.SKILL):
            base = board()
        strip = lambda w: [(t["player_id"], t["drop"]["player_id"], t["gain"], t["bid"]["suggested"],   # noqa: E731
                            t["importance"]["value_dollars"]) for t in w["targets"] if t["pos"] != "QB"]
        self.assertEqual(strip(self.healthy), strip(base))
        self.assertEqual(self.healthy["drop_candidates"], base["drop_candidates"])
        self.assertEqual(self.healthy["bid_value"], base["bid_value"])
        self.assertNotIn("QB", [d["pos"] for d in self.healthy["drop_candidates"]])

    def test_an_unvalued_qb_is_never_a_target(self):
        w = board(my_out=True, fa_valued=False)
        self.assertIsNone(row(w))

    def test_the_drop_for_a_qb_add_is_my_out_qb(self):
        """My QB on IR for good costs the lineup nothing, so the QB add drops him (DropCost.best_drop
        with the pickup in his place), never a bench receiver who covers a week."""
        r = row(self.out)
        self.assertEqual(r["drop"]["player_id"], MY_QB)
        self.assertEqual(self.out["plan"]["steps"][0]["drop"]["id"], MY_QB)


class QBDropPairing(unittest.TestCase):
    def test_a_backup_qb_is_the_drop_for_a_better_qb(self):
        """My starter out for good, a backup QB of mine starting at 9: a free agent at 18 is a target
        and his drop is whichever QB of mine the best lineup misses least with him in."""
        w = board(my_out=True, my_backup=9.0)
        r = row(w)
        self.assertIsNotNone(r)
        self.assertIn(r["drop"]["player_id"], (MY_QB, "25"))
        self.assertGreaterEqual(r["importance"]["pts_over_lineup"], waivers.MIN_GAIN)

    def test_drop_cost_floors_the_qb_spot_at_the_waiver_qb(self):
        """DropCost unit: with the QB floor (the 4th-best free-agent QB), a backup QB no better than
        the floor costs nothing to drop, and a QB add over a starter gains net of him."""
        wk = 13
        slots = ["QB", "RB", "WR", "TE", "K", "DEF"]
        later = range(wk + 1, LAST_REG_WEEK + 1)
        card = lambda pid, pos, v: {"id": pid, "name": pid, "pos": pos,   # noqa: E731
                                    "ros": {"weekly": {w: v for w in later}, "value": v, "byes": []}}
        cards = [card("qb1", "QB", 14.0), card("qb2", "QB", 8.0), card("rb", "RB", 10.0), card("wr", "WR", 9.0),
                 card("te", "TE", 7.0), card("k", "K", 8.0), card("def", "DEF", 7.0)]
        floors = {"QB": {w: 12.0 for w in later}}
        dc = waivers.DropCost(slots, cards, wk, floors)
        self.assertEqual(dc.loss("qb2"), 0.0)
        add = ("QB", {w: 20.0 for w in later})
        self.assertLess(dc.loss("qb2", add), 0.0)
        self.assertEqual(dc.best_drop([{"player_id": "qb1", "name": "qb1", "ros": 14.0},
                                       {"player_id": "qb2", "name": "qb2", "ros": 8.0}], add)["player_id"], "qb2")


class QBFloor(unittest.TestCase):
    def test_drop_cost_gets_the_waiver_qb_floor(self):
        """DropCost's QB spot is floored at the 4th-best free-agent QB (weekly_floors), as RB/WR/TE,
        K and DEF are: here the 7.0 QB (18, 9, 8, 7 on waivers), delivered."""
        made, real = [], waivers.DropCost.__init__

        def init(self, *a, **kw):
            real(self, *a, **kw)
            made.append(self)
        with mock.patch.object(waivers.DropCost, "__init__", init):
            board(my_out=True)
        dc = made[0]
        j = dc.slots.index("QB")
        # The cards' delivered basis (delivery.py) puts later weeks under the 7.0 a week, by the horizon's factor
        # (refit 29 Dec 2026: down to 0.715 fifteen weeks out).
        lo = min(delivery.TABLE["pooled"].values()) * 7.0 - 0.01
        fl = [dc.floors[w][j] for w in dc.weeks]
        self.assertTrue(fl and all(lo < f <= 7.0 for f in fl), fl)
        self.assertEqual(fl, sorted(fl, reverse=True), "further ahead never delivers more")


class UnvaluedStarter(unittest.TestCase):
    """Review B1: my starting QB has no value from our model (Sleeper's starter, kept by
    model._keep_qbs) is not an empty QB spot. No free-agent QB is a target then (a valued free agent
    is never measured against 0); a roster with no QB at all is a real empty spot."""

    def test_an_unvalued_starter_is_not_an_empty_spot(self):
        b = board(my_unvalued=True, full=True)
        # The board's lineup still starts him (model._keep_qbs: Sleeper's starter).
        self.assertIn(MY_QB, waivers.board_lineup(b["players"], set(fixtures.inputs().starters)))
        w = b["waivers"]
        self.assertEqual([t["player_id"] for t in w["targets"] if t["pos"] == "QB"], [])
        self.assertNotIn("QB", [(s.get("add") or {}).get("pos") for s in w["plan"]["steps"]])

    def test_no_qb_on_my_roster_keeps_the_qb_targets(self):
        w = board(no_qb=True)
        qbs = [t for t in w["targets"] if t["pos"] == "QB"]
        self.assertTrue(qbs, [t["player_id"] for t in w["targets"]])
        self.assertEqual(qbs[0]["importance"]["class"], "starter now")
        self.assertGreaterEqual(qbs[0]["importance"]["pts_over_lineup"], waivers.MIN_GAIN)


class QBJobsBeforeTheCut(unittest.TestCase):
    """Review S3: a free-agent QB who can't start or cover in any week never becomes an importance
    job, so ~25 of them take no place in the cut (QUICK_ROWS/IMPORTANCE_ROWS), the rows shown or
    plan_top: the RB/WR/TE rows and their full-simulation flags are those of a build without QBs."""

    @LINE_ESTIMATE_OFF
    def test_many_waiver_qbs_leave_the_rb_wr_te_rows_alone(self):
        # 22 waiver QBs who can't start or cover (under 17 a week against my 20) and three close enough
        # to be simulated (18.5-19.5), whom qb_raises_lineup then drops ("bench").
        close = {"350": 19.5, "351": 19.0, "352": 18.5}
        pool = {**POOL_QBS, **{str(300 + i): round(16.0 - 0.3 * i, 1) for i in range(22)}, **close}
        use = [fixtures.USAGE["20"], fixtures.USAGE["21"]]
        skill = {str(400 + i): (f"More W{i}", ("WR", "RB")[i % 2], "BCD"[i % 3] * 3,
                                [u and (max(u[0] - i // 4, 0), u[1], u[2], 0) for u in use[i % 2]])
                 for i in range(12)}
        cut = dict(QUICK_ROWS=4, IMPORTANCE_ROWS=2)
        seen = []
        with mock.patch.multiple(waivers, **cut):
            w = board(fa_qb=15.0, pool=pool, spy=seen, skill=skill)
            with mock.patch.object(waivers, "TARGET_POS", waivers.SKILL):
                base = board(fa_qb=15.0, pool=pool, skill=skill)
        strip = lambda w: [(t["player_id"], t["drop"]["player_id"], t["gain"], t["bid"]["suggested"],   # noqa: E731
                            t["importance"]["value_dollars"], bool(t["importance"].get("quick")))
                           for t in w["targets"] if t["pos"] != "QB"]
        # 14 RB/WR/TE free agents; those who'd play for me are listed (11 Dec: no depth rows)
        self.assertGreater(len(strip(base)), 4, strip(base))
        self.assertTrue(any(x[-1] for x in strip(base)), "the cut must bind")
        self.assertEqual(strip(w), strip(base))
        self.assertEqual(w["plan"]["steps"], base["plan"]["steps"])
        # Owner, 12 Dec 2026 (QB margin bar): the three close QBs (18.5-19.5 against my healthy 20) fill
        # no hole and beat him by under QB_BEAT_MARGIN in every week, so job_ok asks none of them (was:
        # the three were simulated, then dropped).
        self.assertEqual({pid for pid, pos in seen if pos == "QB"}, set())
        self.assertEqual([t for t in w["targets"] if t["pos"] == "QB"], [])

    def test_a_qb_who_starts_only_in_later_weeks_is_screened_in(self):
        """My QB 20 this week, 10 a week after: a free agent at 15 doesn't start now but does later
        ("starter soon"); the screen reads every week from his first."""
        r = row(board(fa_qb=15.0, my_later=10.0))
        self.assertIsNotNone(r)
        self.assertEqual(r["importance"]["class"], "starter soon")


class AutoSubQB(unittest.TestCase):
    def test_a_free_agent_qb_is_no_auto_sub_row(self):
        """Was: test_a_free_agent_qb_as_a_better_auto_sub. Owner, 11 Dec 2026: a starter in doubt is no
        waiver need. Auto-subs on, my QB 80% to play: the free agent at 14 is no row and no bid; the
        one line at the end of Waivers names my QB instead."""
        w = board(my_qb=20.0, fa_qb=14.0, doubt=0.8, max_subs=2)
        self.assertIsNone(row(w), [t["player_id"] for t in w["targets"]])
        self.assertIn("Kilo 80%", w["questionable_line"])


class QBRaisesLineup(unittest.TestCase):
    def test_rule(self):
        """Owner, 11 Dec 2026 ("Count start weeks"; "An add counts only if he plays for me"): the start
        weeks' points decide, whatever the class, every position (waivers.plays_for_me)."""
        self.assertFalse(waivers.plays_for_me({"importance": None}))
        imp = lambda cls, pts: {"importance": {"class": cls, "pts_over_lineup": pts}}  # noqa: E731
        self.assertFalse(waivers.plays_for_me(imp("starter now", waivers.MIN_GAIN - 0.01)))
        self.assertTrue(waivers.plays_for_me(imp("starter now", waivers.MIN_GAIN)))
        self.assertTrue(waivers.plays_for_me(imp("starter soon", 1.0)))
        self.assertTrue(waivers.plays_for_me(imp("bench", 0.6)))      # no class cliff
        self.assertFalse(waivers.plays_for_me(imp("future", 0.0)))    # keeper value only

    def test_the_bar_is_the_rows_own_per_week_gain(self):
        """Owner, 12 Dec 2026: the listing bar is the row's "/wk" (gain_wk, the number the row shows as
        gain), not the total: 6 points over 12 weighted weeks (0.5) lists, 5 (0.41) doesn't."""
        imp = lambda pts, g: {"importance": {"class": "starter soon", "pts_over_lineup": pts, "gain_wk": g}}  # noqa: E731
        self.assertFalse(waivers.plays_for_me(imp(5.0, 0.41)))
        self.assertTrue(waivers.plays_for_me(imp(6.0, waivers.MIN_GAIN)))
        self.assertFalse(waivers.plays_for_me(imp(6.0, waivers.MIN_GAIN - 0.01)))


class QBMarginBar(unittest.TestCase):
    """Owner, 12 Dec 2026, "Bigger bar for QB": a free-agent QB counts only in a week he fills a hole
    (my starting QB's bye or certain absence, or under PLAYS_P by our model) or beats my starting QB by
    QB_BEAT_MARGIN (2.0) or more, on DropCost's priced weekly numbers; any other week counts 0. He must
    also clear the per-week bar (MIN_GAIN a weighted week, the row's own "gain")."""

    def dc(self, mine, back=None):
        cards = [{"id": "q", "pos": "QB", "ros": {"weekly": mine, "p_back": back or {}}},
                 {"id": "r", "pos": "RB", "ros": {"weekly": {w: 10.0 for w in range(14, 18)}}}]
        return waivers.DropCost(["QB", "RB"], cards, 13)

    def test_unit_only_the_margin_week_counts(self):
        """My QB 17 a week, 15.5 in Week 15; the free agent 18 a week: only Week 15 (2.5 over him)
        counts, at its full 2.5; the 1.0 weeks count 0. Without the bar every week would count."""
        dc, add = self.dc({14: 17.0, 15: 15.5, 16: 17.0, 17: 17.0}), ("QB", {w: 18.0 for w in range(14, 18)})
        self.assertEqual(waivers.qb_margin_weeks(dc, add, 14), {15})
        self.assertEqual({w: v for w, v in waivers.start_week_gain(dc, None, add, 14).items() if v}, {15: 2.5})
        with mock.patch.object(waivers, "QB_BEAT_MARGIN", 0.0):
            self.assertEqual(waivers.start_week_gain(dc, None, add, 14), {14: 1.0, 15: 2.5, 16: 1.0, 17: 1.0})
        # an RB pickup is never held to the QB bar
        self.assertEqual(waivers.start_week_gain(dc, None, ("RB", {w: 11.0 for w in range(14, 18)}), 14),
                         {w: 1.0 for w in range(14, 18)})

    def test_unit_holes_count(self):
        """My QB's bye (Week 16), a certain absence (0 in Week 17) and a week our model has him under
        PLAYS_P (Week 15, 30% back): holes, so those weeks count whatever the margin."""
        dc = self.dc({14: 17.0, 15: 5.1, 16: None, 17: 0.0}, back={15: 0.3})
        add = ("QB", {w: 18.0 for w in range(14, 18)})
        self.assertEqual(waivers.qb_margin_weeks(dc, add, 14), {15, 16, 17})
        self.assertEqual(sorted(w for w, v in waivers.start_week_gain(dc, None, add, 14).items() if v), [15, 16, 17])

    def test_unit_superflex_has_no_qb_bar(self):
        cards = [{"id": "q", "pos": "QB", "ros": {"weekly": {w: 17.0 for w in range(14, 18)}}}]
        dc = waivers.DropCost(["QB", "SUPER_FLEX"], cards, 13)
        self.assertIsNone(waivers.qb_margin_weeks(dc, ("QB", {14: 18.0}), 14))

    def test_one_point_better_every_week_is_no_row_and_no_job(self):
        seen = []
        w = board(my_qb=17.0, fa_qb=18.0, spy=seen)
        self.assertIsNone(row(w))
        self.assertNotIn(FA_QB, [pid for pid, _ in seen])       # job_ok skips a QB who can't qualify
        self.assertNotIn("QB", [(s.get("add") or {}).get("pos") for s in w["plan"]["steps"]])

    def test_a_big_margin_week_counts_alone(self):
        """1.0 better every week, my QB 8 in Week 10: only Week 10 counts (0.59 a weighted week here).
        A single 2.5-point week (unit test above) clears the margin but not the per-week bar on this
        board (about 0.18 a week over 12.25 weighted weeks), so it is no row."""
        w = board(my_qb=17.0, fa_qb=18.0, my_weeks={10: 8.0})
        r = row(w)
        self.assertIsNotNone(r)
        self.assertEqual(list(gains(r)), [10])
        self.assertGreaterEqual(r["gain"], waivers.MIN_GAIN)
        self.assertAlmostEqual(r["gain"], r["importance"]["pts_over_lineup"] / per_week(w), delta=0.01)
        self.assertIsNone(row(board(my_qb=17.0, fa_qb=18.0, my_weeks={10: 15.5})))

    def test_my_qb_ruled_out_this_week_only_gives_a_this_week_row(self):
        """My QB (20) ruled out this week only, the free agent 18: a hole this week alone, so job_ok asks
        him on this week's hole (no later week qualifies) and the row's gain is this week's."""
        seen = []
        w = board(my_qb=20.0, fa_qb=18.0, my_weeks={fixtures.WEEK: 0.0}, statuses={MY_QB: "Out"}, spy=seen)
        self.assertIn(FA_QB, [pid for pid, _ in seen])
        r = row(w)
        self.assertIsNotNone(r, [t["player_id"] for t in w["targets"]])
        self.assertEqual(list(gains(r)), [fixtures.WEEK])
        self.assertGreaterEqual(r["gain"], waivers.MIN_GAIN)

    def test_my_qbs_bye_gives_a_cover_row(self):
        """1.0 better every week, my QB on bye in Week 16: a cover row on Week 16 alone (0.57 a week)."""
        w = board(my_qb=17.0, fa_qb=18.0, my_weeks={16: None})
        r = row(w)
        self.assertIsNotNone(r)
        self.assertEqual(list(gains(r)), [16])
        self.assertGreaterEqual(r["gain"], waivers.MIN_GAIN)


def gains(r):
    """{week: gain} of a row's importance, the weeks with any."""
    return {x["week"]: x["gain"] for x in r["importance"]["weeks"] if x["gain"]}


def weights(w):
    """The board's one set of week weights (bid_value.week_weights: Weeks 15-17 at 1.5 x my playoff
    chance), as board.waivers.bid_value shows them."""
    return {int(k): v for k, v in w["bid_value"]["weights"].items()}


def per_week(w, first=fixtures.WEEK):
    return sum(v for k, v in weights(w).items() if first <= k <= LAST_REG_WEEK)


class CountStartWeeks(unittest.TestCase):
    """D1 (owner, 11 Dec 2026, "Count start weeks"): a free-agent QB is judged only on the weeks he
    would start or cover for my QB (this week from the planner), on the priced weekly values
    (DropCost's lineup, QB spot floored at the 4th-best waiver QB), Weeks 15-17 at 1.5 x my playoff
    chance (review B1: the weights every row and its $ a point use). The row's gain, its bid's value
    and the plan read that one number."""

    def check_one_number(self, r, w, faab=None):
        imp, wt = r["importance"], weights(w)
        self.assertAlmostEqual(imp["pts_over_lineup"], round(sum(wt[k] * g for k, g in gains(r).items()), 1), delta=0.06)
        self.assertAlmostEqual(r["gain"], imp["pts_over_lineup"] / per_week(w), delta=0.01)
        faab = 1e9 if faab is None else faab
        # the bid's value: those points in $ (+ keeper $), capped at my FAAB (bid_value.importance)
        want = imp["pts_over_lineup"] * imp["dollars_per_point"] + imp["future_dollars"]
        self.assertTrue(abs(imp["value_dollars"] - want) <= 0.1 or (want > faab and imp["value_dollars"] == faab),
                        (imp["value_dollars"], want, faab))
        self.assertLessEqual(imp["suggested"], max(imp["value_dollars"], 0))

    def test_a_one_week_dip_adds_only_that_weeks_gain(self):
        """My QB 20 a week but 6 in Week 9: the free agent at 18 adds his Week 9 edge and nothing else.
        Was a dip to 10 (5.4 points, 0.44 a weighted week): under the owner's 12 Dec bar (the row's own
        "/wk" >= MIN_GAIN) that is no row, so the dip is deeper here."""
        w = board(my_weeks={9: 6.0})
        r = row(w)
        self.assertIsNotNone(r)
        self.assertEqual(list(gains(r)), [9])
        self.assertTrue(0 < gains(r)[9] <= 12.0, gains(r))
        self.assertAlmostEqual(r["importance"]["pts_over_lineup"], gains(r)[9], delta=0.06)
        self.check_one_number(r, w)
        self.assertGreaterEqual(r["gain"], waivers.MIN_GAIN)
        self.assertTrue(waivers.plan_target(r))
        # the 10-point dip: 0.44 a weighted week, no row (owner, 12 Dec 2026)
        self.assertIsNone(row(board(my_weeks={9: 10.0})))

    def test_my_qb_on_bye_in_week_16_gives_that_week_times_1_5(self):
        w = board(my_weeks={16: None})
        r = row(w)
        self.assertIsNotNone(r)
        self.assertEqual(list(gains(r)), [16])
        # 18 (delivered) over the waiver QB floor (7, delivered) that week
        self.assertTrue(8.0 < gains(r)[16] < 11.0, gains(r))
        # 1.5 x my playoff chance (bid_value.week_weights), never a flat 1.5 (review B1)
        p = w["bid_value"]["playoff_prob"]
        p = 0.5 if p is None else p
        self.assertLess(p, 1.0)
        self.assertAlmostEqual(weights(w)[16], 1.5 * p)
        self.assertAlmostEqual(r["importance"]["pts_over_lineup"], 1.5 * p * gains(r)[16], delta=0.06)
        self.check_one_number(r, w)

    def test_the_drops_cost_is_netted(self):
        """The same bye, with WR "3" (the free drop) a possible keeper: the QB's drop now costs lineup
        points, and his start-week gain is net of them."""
        # The netted row is worth 0.9 points (0.07 a weighted week): under the 12 Dec per-week bar it is
        # no row, so the netting is read with the bar lowered (MIN_GAIN is the bar plays_for_me reads).
        self.assertIsNone(row(board(my_weeks={16: None}, keepers={"3"})))
        with mock.patch.object(waivers, "MIN_GAIN", 0.05):
            wc = board(my_weeks={16: None}, keepers={"3"})
            free, costly = row(board(my_weeks={16: None})), row(wc)
        self.assertNotEqual(costly["drop"]["player_id"], free["drop"]["player_id"])
        self.assertLess(costly["importance"]["pts_over_lineup"], free["importance"]["pts_over_lineup"] - 1.0)
        self.check_one_number(costly, wc)

    def test_a_healthy_better_qb_of_mine_gives_no_row(self):
        w = board()
        self.assertEqual([t["player_id"] for t in w["targets"] if t["pos"] == "QB"], [])

    def test_the_plan_step_reads_the_same_gain(self):
        """My QB out: the QB step's bid and the row's are one, from the start-week gain."""
        w = board(my_out=True)
        r, step = row(w), w["plan"]["steps"][0]
        self.assertEqual(step["add"]["id"], FA_QB)
        self.check_one_number(r, w, w["faab_left"])
        # R6: the step's gain_ros is the later weeks' gain (a weighted week), this week's apart
        self.assertEqual(step["gain_ros"], r["gain_ros"])
        self.assertEqual(step["gain_week"], r["gain_week"])
        self.assertEqual(step["importance"]["pts_over_lineup"], r["importance"]["pts_over_lineup"])
        self.assertEqual(step["importance"]["suggested"], r["importance"]["suggested"])


class QBDropsForAnyAdd(unittest.TestCase):
    """D2 (owner, 11 Dec 2026, "Yes, any add"): my QBs are drop candidates for any add, priced by
    DropCost (QB spot floored at the 4th-best waiver QB). WR "3" is made a possible keeper so the
    spare QB is the only free drop."""

    def test_a_spare_qb_is_the_cheapest_drop_for_a_wr_add(self):
        w = board(my_backup=6.0, keepers={"3"})
        r = row(w, "20")
        self.assertEqual(r["drop"]["player_id"], "25")
        self.assertEqual(w["plan"]["steps"][0]["drop"]["id"], "25")
        d = next(d for d in w["drop_candidates"] if d["player_id"] == "25")
        # a bench drop (a stream may take him when its gain is over this cost)
        self.assertEqual((d["lineup_cost"], d["start_weeks"], d["starter"]), (0.0, [], False))

    def test_a_qb_drops_worth_is_his_lineup_cost(self):
        """A backup QB (15) behind my 20 is worth his lineup cost (0: he never starts), not his rest of
        season: a receiver who starts for me (ROS 13.4, under the QB's 15) still has him as his drop
        (the ROS bar reads drop_worth; WR "2" a keeper too, so no bench WR ties him). Since 11 Dec ("an add counts only if he plays") the weak
        receiver "23" of the first version of this test is no row at all."""
        r = row(board(my_backup=15.0, keepers={"2", "3"}), "20")
        self.assertIsNotNone(r)
        self.assertLess(r["ros"], 15.0)
        self.assertEqual(r["drop"]["player_id"], "25")

    def test_my_only_starting_qb_is_not_dropped_for_a_wr_add(self):
        w = board(keepers={"3"})
        r = row(w, "20")
        self.assertIsNotNone(r)
        self.assertNotEqual(r["drop"]["player_id"], MY_QB)
        self.assertNotIn(MY_QB, [d["player_id"] for d in w["drop_candidates"]])

    def test_my_starting_qb_goes_when_the_add_replaces_him(self):
        """A free-agent QB at 25 over my 20: the QB add's cheapest drop is my QB (DropCost: the
        pickup takes his weeks), not a receiver."""
        r = row(board(fa_qb=25.0, keepers={"3"}))
        self.assertEqual(r["drop"]["player_id"], MY_QB)

    def test_a_possible_keeper_qb_is_never_dropped(self):
        w = board(my_backup=6.0, keepers={"3", "25"})
        self.assertNotIn("25", [t["drop"]["player_id"] for t in w["targets"]])
        self.assertNotIn("25", [d["player_id"] for d in w["drop_candidates"]])
        self.assertNotIn("25", [str((s.get("drop") or {}).get("id")) for s in w["plan"]["steps"]])


class QBFilterInTheCut(unittest.TestCase):
    """Review S3c/S3d: three simulated QBs who fail the rule (no start-week points) but carry keeper
    value worth more than most RB/WR/TE rows. The QB filter in the cut's ranking and before
    order/plan_top keeps them from taking a full simulation an RB/WR/TE row needs."""

    @LINE_ESTIMATE_OFF
    def test_valuable_failing_qbs_take_no_place(self):
        close = {"350": 19.5, "351": 19.0, "352": 18.5}
        pool = {**POOL_QBS, **close}
        use = [fixtures.USAGE["20"], fixtures.USAGE["21"]]
        skill = {str(400 + i): (f"More W{i}", ("WR", "RB")[i % 2], "BCD"[i % 3] * 3,
                                [u and (max(u[0] - i // 4, 0), u[1], u[2], 0) for u in use[i % 2]])
                 for i in range(12)}
        fut = {q: 400.0 for q in close}
        # keeper $ uncapped (FUTURE_CAP 1): the failing QBs are worth more than any RB/WR/TE row
        with mock.patch.multiple(waivers, QUICK_ROWS=4, IMPORTANCE_ROWS=2), \
                mock.patch.object(waivers.bid_value, "FUTURE_CAP", 1.0):
            w = board(fa_qb=15.0, pool=pool, skill=skill, future=fut)
            with mock.patch.object(waivers, "TARGET_POS", waivers.SKILL):
                base = board(fa_qb=15.0, pool=pool, skill=skill)
        strip = lambda w: [(t["player_id"], t["drop"]["player_id"], t["gain"], t["bid"]["suggested"],   # noqa: E731
                            t["importance"]["value_dollars"], bool(t["importance"].get("quick")))
                           for t in w["targets"] if t["pos"] != "QB"]
        self.assertTrue(any(x[-1] for x in strip(base)), "the cut must bind")
        self.assertEqual(strip(w), strip(base))
        self.assertEqual(w["plan"]["steps"], base["plan"]["steps"])
        self.assertEqual([t for t in w["targets"] if t["pos"] == "QB"], [])


if __name__ == "__main__":
    unittest.main()
