"""Free-agent QBs on Waivers (BACKLOG M4; rule 8: "A target is any free agent who raises my lineup's
expected points", no position limit). A free-agent QB is valued as every QB card (Ctx.ros_live ->
model.qb_ros, then the absence rule), paired with the drop the best lineup misses least
(waivers.DropCost, my QBs included for a QB add), bid on by the same rule (bid_value via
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
import waivers  # noqa: E402
from model import LAST_REG_WEEK  # noqa: E402

FA_QB = "24"
MY_QB = "11"


def flat(v, wk, first=None):
    """{week: v} from wk to the last regular week; `first` weeks before it are 0 (out)."""
    return {w: (0.0 if first is not None and w < first else v) for w in range(wk, LAST_REG_WEEK + 1)}


POOL_QBS = {"26": 9.0, "27": 8.0, "28": 7.0}   # the rest of the waiver QBs: the 4th best is 7


def board(my_qb=20.0, fa_qb=18.0, my_out=False, fa_valued=True, my_backup=None, full=False,
          my_unvalued=False, no_qb=False, pool=None, spy=None, doubt=None, max_subs=None, skill=None,
          my_later=None):
    """The fixture board's waivers with a free-agent QB. my_qb: my QB's points a week (0 this week
    and later weeks while my_out: ruled out, no return in sight); fa_qb: the free agent's.
    my_backup: points a week of a second QB of mine on the bench ("25"), or None.
    my_unvalued: my QB (still Sleeper's starter) has no value from our model (no rest of season, no
    matrix value). no_qb: no QB on my roster. pool: {pid: points a week} for the waiver QBs (default
    POOL_QBS). spy: a list given every importance job's (pid, pos). doubt: my QB's chance to play.
    max_subs: Sleeper's AutoSubs allowance. skill: {pid: (name, pos, team, usage)} more RB/WR/TE
    free agents (fixtures.USAGE rows). my_later: my QB's points a week after this one (else my_qb)."""
    real_ros, real_build, real_imp = model.Ctx.ros_live, waivers.build, waivers.bid_value.importance
    wk = fixtures.WEEK
    pool = POOL_QBS if pool is None else pool
    mine = flat(0.0 if my_out else my_qb, wk)
    if my_later is not None:
        mine = {w: (v if w == wk else my_later) for w, v in mine.items()}
    weeks = {FA_QB: flat(fa_qb, wk), MY_QB: mine, **{q: flat(v, wk) for q, v in pool.items()}}
    if my_backup is not None:
        weeks["25"] = flat(my_backup, wk)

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
        ctx.matrix_values = mv
        for p in players:
            if p["pos"] != "QB" or p["id"] not in weeks:
                continue
            if p["id"] == MY_QB and my_unvalued:
                p.update(ros=None, matrix=None, exp_pts=None, mean_pts=None, healthy_pts=None)
                continue
            v = weeks[p["id"]][wk]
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
    with mock.patch.dict(fixtures.PLAYERS, more), \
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
        b = model.build_board(inp)
    assert not [x for x in inp.warnings if "Bid importance unavailable" in x], inp.warnings
    return b if full else b["waivers"]


def row(w, pid=FA_QB):
    return next((t for t in w["targets"] if t["player_id"] == pid), None)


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
        (the code before M4: TARGET_POS = RB/WR/TE)."""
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
        # The cards' delivered basis (delivery.py) puts later weeks a little under the 7.0 a week.
        fl = [dc.floors[w][j] for w in dc.weeks]
        self.assertTrue(fl and all(0.8 * 7.0 < f <= 7.0 for f in fl), fl)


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

    def test_many_waiver_qbs_leave_the_rb_wr_te_rows_alone(self):
        # 22 waiver QBs who can't start or cover (under 17 a week against my 20) and three close enough
        # to be simulated (18.5-19.5), whom qb_raises_lineup then drops ("bench").
        close = {"350": 19.5, "351": 19.0, "352": 18.5}
        pool = {**POOL_QBS, **{str(300 + i): round(16.0 - 0.3 * i, 1) for i in range(22)}, **close}
        use = [fixtures.USAGE["20"], fixtures.USAGE["21"]]
        skill = {str(400 + i): (f"More W{i}", ("WR", "RB")[i % 2], "BCD"[i % 3] * 3,
                                [u and (max(u[0] - i // 4, 0), u[1], u[2], 0) for u in use[i % 2]])
                 for i in range(12)}
        cut = dict(QUICK_ROWS=8, IMPORTANCE_ROWS=4)
        seen = []
        with mock.patch.multiple(waivers, **cut):
            w = board(fa_qb=15.0, pool=pool, spy=seen, skill=skill)
            with mock.patch.object(waivers, "TARGET_POS", waivers.SKILL):
                base = board(fa_qb=15.0, pool=pool, skill=skill)
        strip = lambda w: [(t["player_id"], t["drop"]["player_id"], t["gain"], t["bid"]["suggested"],   # noqa: E731
                            t["importance"]["value_dollars"], bool(t["importance"].get("quick")))
                           for t in w["targets"] if t["pos"] != "QB"]
        self.assertEqual(len(strip(base)), waivers.TARGET_ROWS, strip(base))   # 14 RB/WR/TE free agents, 10 shown
        self.assertTrue(any(x[-1] for x in strip(base)), "the cut must bind")
        self.assertEqual(strip(w), strip(base))
        self.assertEqual(w["plan"]["steps"], base["plan"]["steps"])
        self.assertEqual({pid for pid, pos in seen if pos == "QB"}, set(close))
        self.assertEqual([t for t in w["targets"] if t["pos"] == "QB"], [])

    def test_a_qb_who_starts_only_in_later_weeks_is_screened_in(self):
        """My QB 20 this week, 10 a week after: a free agent at 15 doesn't start now but does later
        ("starter soon"); the screen reads every week from his first."""
        r = row(board(fa_qb=15.0, my_later=10.0))
        self.assertIsNotNone(r)
        self.assertEqual(r["importance"]["class"], "starter soon")


class AutoSubQB(unittest.TestCase):
    def test_a_free_agent_qb_as_a_better_auto_sub(self):
        """Auto-subs on (max_subs 2), my QB 80% to play: a free agent at 14 is an auto-sub row with
        a positive gain this week."""
        w = board(my_qb=20.0, fa_qb=14.0, doubt=0.8, max_subs=2)
        r = row(w)
        self.assertIsNotNone(r, [t["player_id"] for t in w["targets"]])
        self.assertEqual(r["importance"]["class"], "auto-sub")
        now = next(x for x in r["importance"]["weeks"] if x["week"] == fixtures.WEEK)
        self.assertGreater(now["gain"], 0)


class QBRaisesLineup(unittest.TestCase):
    def test_rule(self):
        self.assertFalse(waivers.qb_raises_lineup({"importance": None}))
        imp = lambda cls, pts: {"importance": {"class": cls, "pts_over_lineup": pts}}  # noqa: E731
        self.assertFalse(waivers.qb_raises_lineup(imp("starter now", waivers.MIN_GAIN - 0.01)))
        self.assertTrue(waivers.qb_raises_lineup(imp("starter now", waivers.MIN_GAIN)))
        self.assertTrue(waivers.qb_raises_lineup(imp("auto-sub", 1.0)))
        self.assertTrue(waivers.qb_raises_lineup(imp("starter soon", 1.0)))
        self.assertFalse(waivers.qb_raises_lineup(imp("bench", 9.0)))     # injury depth only
        self.assertFalse(waivers.qb_raises_lineup(imp("future", 9.0)))    # keeper value only


if __name__ == "__main__":
    unittest.main()
