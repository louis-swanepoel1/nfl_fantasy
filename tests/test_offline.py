"""Offline tests: every rule against a synthetic league (tests/fixtures.py).

No network, same result every run, so these gate every deploy.
    python -m unittest tests.test_offline -v
"""
import json
import sys
import unittest
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import fixtures  # noqa: E402
import kdef  # noqa: E402
import lineup as LU  # noqa: E402
import model  # noqa: E402
import sources  # noqa: E402
import waivers  # noqa: E402
from model import Ctx, build_board, role, season_share  # noqa: E402


# These suites test the board's rules on synthetic inputs, offline. The model blend has its own suites
# (tests.test_blend_live, tests.test_blend_model); with its switch on, a board built here would go and load the
# blend's real source files (on a runner: downloads, minutes a test). So the switch is off for this module.
def setUpModule():
    import tempfile
    import blend_live
    global _BLEND_OFF
    d = tempfile.TemporaryDirectory()
    off = Path(d.name) / "blend_switch.json"
    off.write_text('{"positions": {"RB": false, "WR": false, "TE": false}}')
    p = mock.patch.object(blend_live, "SWITCH", off)
    p.start()
    _BLEND_OFF = (d, p)


def tearDownModule():
    d, p = _BLEND_OFF
    p.stop()
    d.cleanup()


def board(**kw):
    return build_board(fixtures.inputs(**kw))


class Sources(unittest.TestCase):
    def test_kickoffs_follow_us_clock_change(self):
        # 13:00 ET is 19:00 SAST before US clocks change (EDT) and 20:00 after (EST).
        before = {"gameday": "2026-10-25", "gametime": "13:00"}
        after = {"gameday": "2026-11-08", "gametime": "13:00"}
        self.assertEqual(sources.sast(sources.kickoff_utc(before)), "Sun 25 Oct 19:00")
        self.assertEqual(sources.sast(sources.kickoff_utc(after)), "Sun 08 Nov 20:00")

    def test_name_matching(self):
        self.assertEqual(sources.norm_name("Travis Etienne Jr."), sources.norm_name("Travis Etienne"))
        self.assertEqual(sources.norm_name("Amon-Ra St. Brown"), sources.norm_name("Amon Ra St Brown"))
        self.assertEqual(sources.nflverse_team("LAR"), "LA")
        self.assertEqual(sources.nflverse_team("KC"), "KC")

    def test_numbers_tolerate_blanks(self):
        self.assertEqual(sources.num(""), 0.0)
        self.assertEqual(sources.num("NA", None), None)
        self.assertEqual(sources.num("x"), 0.0)

    def test_get_retries_then_succeeds(self):
        calls = {"n": 0}

        class Resp:
            headers = {}
            def read(self): return b"ok"
            def __enter__(self): return self
            def __exit__(self, *a): return False

        def flaky(req, timeout):
            calls["n"] += 1
            if calls["n"] < 3:
                raise urllib.error.URLError("blip")
            return Resp()
        with mock.patch("urllib.request.urlopen", flaky), mock.patch("time.sleep"):
            body, _ = sources._get("https://example.invalid/x")
        self.assertEqual(body, b"ok")
        self.assertEqual(calls["n"], 3)

    def test_get_does_not_retry_404(self):
        calls = {"n": 0}

        def missing(req, timeout):
            calls["n"] += 1
            raise urllib.error.HTTPError("u", 404, "nf", {}, None)
        with mock.patch("urllib.request.urlopen", missing), mock.patch("time.sleep"):
            with self.assertRaises(urllib.error.HTTPError):
                sources._get("https://example.invalid/x")
        self.assertEqual(calls["n"], 1)


class SnapPositions(unittest.TestCase):
    """nflverse snap counts label some teams' backs "HB": they are backs, and their snap rows count
    (reports/research_backfield_split.md). Dropping "HB" from sources.SNAP_POSITIONS must fail here."""

    def test_a_back_listed_hb_keeps_his_snaps(self):
        import csv
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            f = sources.Fetcher(Path(tmp))
            cols = ["game_type", "week", "player", "team", "position", "offense_pct"]
            rows = [["REG", "1", "Back Listed Hb", "AAA", "HB", "0.7"], ["REG", "1", "Back Listed Rb", "AAA", "RB", "0.3"],
                    ["REG", "1", "A Guard", "AAA", "G", "1"], ["REG", "1", "A Corner", "AAA", "CB", "0.01"],
                    ["REG", "1", "Wideout Returner", "AAA", "WR/R", "0.4"], ["REG", "1", "A Lineman", "AAA", "G/T", "1"]]
            with (Path(tmp) / "snap_counts_2026.csv").open("w", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(cols)
                w.writerows(rows)
            got = {r["player"]: r["offense_pct"] for r in f.snaps(2026)}
        self.assertEqual(got, {"Back Listed Hb": "0.7", "Back Listed Rb": "0.3"})

    def test_labels_are_a_whitelist(self):
        """Only our positions' labels and "HB" count. A defender's or a lineman's never does: a back and
        a cornerback of the same name on one team would share a snap row (name, team and week)."""
        for label, kept in (("RB", True), ("HB", True), ("WR", True), ("TE", True), ("QB", True), ("FB", True), ("K", True),
                            ("CB", False), ("WR/R", False), ("LB/F", False), ("G/T", False), ("T", False), ("", False), (None, False)):
            self.assertEqual(sources.snap_label_kept(label), kept, label)

    def test_offline_history_reads_snaps_by_the_live_rule(self):
        """own_model_eval.history_from_cache filters snap rows as Fetcher.snaps does: read unfiltered,
        the tests had snap shares the board did not (how the "HB" fault stayed hidden)."""
        src = (Path(sources.__file__).parent / "own_model_eval.py").read_text()
        self.assertIn('if sources.snap_label_kept(r.get("position"))', src)

    def test_the_hb_back_gets_a_snap_share_in_the_history(self):
        import own_model as OM
        pw = [{"player_id": "g1", "player_display_name": "Back Listed Hb", "position": "RB", "season": 2026, "week": 1,
               "season_type": "REG", "team": "AAA", "carries": 10, "targets": 2}]
        kept = [r for r in [{"player": "Back Listed Hb", "team": "AAA", "week": "1", "game_type": "REG",
                             "position": "HB", "offense_pct": "0.7"}] if sources.snap_label_kept(r["position"])]
        h = OM.History({2026: pw}, [], {}, {2026: kept})
        self.assertEqual(h.extra.get(("g1", 2026, 1), {}).get("snap"), 0.7)


class DataPolicy(unittest.TestCase):
    def test_current_season_weighted_most(self):
        shares = [season_share(y, 2026) for y in range(2020, 2027)]
        self.assertAlmostEqual(sum(shares), 1.0)
        self.assertEqual(max(shares), season_share(2026, 2026))
        self.assertEqual(season_share(2019, 2026), 0.0)

    def test_matrix_ramp_grows_current_season(self):
        """Decision matrix fit: the current season's share is 0.6 x n/(n+10) of the
        weight with n weeks in, past seasons decay 0.7 each; it always sums to 1."""
        from model import ramp_share
        for n in (1, 4, 10, 17):
            shares = [ramp_share(y, 2026, n) for y in range(2020, 2027)]
            self.assertAlmostEqual(sum(shares), 1.0)
            self.assertAlmostEqual(shares[-1], 0.6 * n / (n + 10))
            past = shares[:-1][::-1]
            for a, b in zip(past, past[1:]):
                self.assertAlmostEqual(b / a, 0.7)
        self.assertGreater(ramp_share(2026, 2026, 10), ramp_share(2025, 2026, 10))  # after 8 weeks of rows (Week 10), this season most
        self.assertLess(ramp_share(2026, 2026, 3), ramp_share(2025, 2026, 3))      # early on, last season most
        self.assertEqual(ramp_share(2019, 2026, 10), 0.0)

    def test_replay_never_sees_todays_sleeper_statuses(self):
        """A replay of a past week ranks on that week's injury report: Sleeper's
        statuses are today's (Nacua on IR in Week 12 zeroed him in a Week 5 replay)."""
        seen = []

        def fake_live(U, season, week, sleeper_players=None):
            seen.append(sleeper_players)
            return {}, {}
        for source, expect_none in (("nflverse", True), ("sleeper", False)):
            inp = fixtures.inputs()
            inp.injury_source = source
            inp.matrix = object()
            with mock.patch("matrix.live", side_effect=fake_live):
                build_board(inp)
            self.assertEqual(seen[-1] is None, expect_none, source)

    def test_rb_role_noise_uses_carries_and_backs(self):
        """Rule 3 for running backs: a receiver being out doesn't make an RB's game
        noise (Croskey-Merritt, Week 11 of 2026: back from injury as the lead back);
        his backfield-mate being out and his carries jumping does."""
        from types import SimpleNamespace
        def rows(ab_car, rb2_car, wr_out):
            out = [{"player_id": "A", "player_display_name": "Back A", "position": "RB", "team": "T", "carries": ab_car, "targets": 1},
                   {"player_id": "W", "player_display_name": "Wide W", "position": "WR", "team": "T", "carries": 0, "targets": 0 if wr_out else 9}]
            if rb2_car is not None:
                out.append({"player_id": "B", "player_display_name": "Back B", "position": "RB", "team": "T", "carries": rb2_car, "targets": 1})
            return out
        weeks = {1: rows(14, 14, False), 2: rows(13, 14, False), 3: rows(13, 13, False),
                 4: rows(14, 14, True),      # receiver out: A's share unchanged -> clean
                 5: rows(26, None, False)}   # back B out, A's carries jump -> inflated
        d = SimpleNamespace(team={("T", w): {"tgt": 30, "car": 30} for w in weeks},
                            by_team_week={("T", w): r for w, r in weeks.items()},
                            rows={pid: {w: next(x for x in r if x["player_id"] == pid) for w, r in weeks.items()
                                        if any(x["player_id"] == pid for x in r) and not (pid == "W" and r[1]["targets"] == 0)}
                                  for pid in ("A", "B", "W")},
                            snap={}, _core={})
        a_tgt = {1: 1, 2: 1, 3: 1, 4: 4, 5: 1}   # week 4: 4 targets with the receiver out (old rule: "inflated")
        games = [{"week": w, "team": "T", "healthy": True, "team_att": 30, "row": {"position": "RB"},
                  "share": a_tgt[w] / 30, "carry_share": next(x for x in weeks[w] if x["player_id"] == "A")["carries"] / 30}
                 for w in sorted(weeks, reverse=True)]
        model._mark_noise(d, games, "A", "T", 6)
        noise = {g["week"]: g["noise"] for g in games}
        self.assertEqual(noise[4], [])
        self.assertTrue(any("Back B" in n for n in noise[5]))

    def test_only_a_higher_ranked_teammate_inflates_a_role(self):
        """WR1 out: the WR2's jump is inflated. WR3 out: the WR1's week is a normal week
        (McConkey, Week 11 of 2026: a fringe receiver out didn't inflate him)."""
        from types import SimpleNamespace
        def wk(one, two, three):
            return [{"player_id": pid, "player_display_name": pid, "position": "WR", "team": "T", "carries": 0, "targets": t}
                    for pid, t in (("WR1", one), ("WR2", two), ("WR3", three)) if t is not None]
        weeks = {1: wk(9, 6, 5), 2: wk(9, 6, 5), 3: wk(9, 6, 5), 4: wk(9, 6, 5),
                 5: wk(12, 7, None),   # WR3 out: WR1 up a little
                 6: wk(None, 11, 6)}   # WR1 out: WR2 jumps
        def make():
            return SimpleNamespace(team={("T", w): {"tgt": 30, "car": 20} for w in weeks},
                                   by_team_week={("T", w): r for w, r in weeks.items()},
                                   rows={pid: {w: x for w, r in weeks.items() for x in r if x["player_id"] == pid}
                                         for pid in ("WR1", "WR2", "WR3")}, snap={}, _core={})
        def games(pid):
            return [{"week": w, "team": "T", "healthy": True, "team_att": 30, "row": {"position": "WR"}, "carry_share": 0.0,
                     "share": next((x["targets"] for x in weeks[w] if x["player_id"] == pid), 0) / 30}
                    for w in sorted(weeks, reverse=True) if any(x["player_id"] == pid for x in weeks[w])]
        g1 = games("WR1")
        model._mark_noise(make(), g1, "WR1", "T", 7)
        self.assertEqual({g["week"]: g["noise"] for g in g1}[5], [])
        g2 = games("WR2")
        model._mark_noise(make(), g2, "WR2", "T", 7)
        self.assertTrue(any("WR1" in n for n in {g["week"]: g["noise"] for g in g2}[6]))

    def test_rule3_inflated_game_counts_when_the_teammate_is_out_again(self):
        """Rule 3, conditional (Okonkwo, Week 12 of 2026: McLaurin still out): a game inflated by
        a teammate's absence is noise only while he's expected back. Out again this week (out_now,
        or d.out_now), it is the current role and counts fully. Expected back, or unknown, it stays
        noise. Behind model.NOISE_IF_BACK_ONLY, on since 27 Nov 2026 for RB and WR (sound path):
        off, or for a TE, the old rule holds whatever out_now says."""
        from types import SimpleNamespace
        def wk(one, two):
            return [{"player_id": pid, "player_display_name": pid, "position": "WR", "team": "T", "carries": 0, "targets": t}
                    for pid, t in (("WR1", one), ("WR2", two)) if t is not None]
        weeks = {1: wk(9, 6), 2: wk(9, 6), 3: wk(9, 6), 4: wk(9, 6), 5: wk(None, 11)}
        def make(out_now=None):
            d = SimpleNamespace(team={("T", w): {"tgt": 30, "car": 20} for w in weeks},
                                by_team_week={("T", w): r for w, r in weeks.items()},
                                rows={pid: {w: x for w, r in weeks.items() for x in r if x["player_id"] == pid}
                                      for pid in ("WR1", "WR2")}, snap={}, _core={})
            if out_now is not None:
                d.out_now = out_now
            return d
        def games():
            return [{"week": w, "team": "T", "healthy": True, "team_att": 30, "row": {"position": "WR"}, "carry_share": 0.0,
                     "share": next(x["targets"] for x in weeks[w] if x["player_id"] == "WR2") / 30}
                    for w in sorted(weeks, reverse=True)]
        def noise(**kw):
            g = games()
            d = make(kw.pop("attr", None))
            model._mark_noise(d, g, "WR2", "T", 6, **kw)
            return {x["week"]: x for x in g}[5]
        with mock.patch.object(model, "NOISE_IF_BACK_ONLY", True):
            self.assertTrue(noise()["noise"])                            # nobody known out: noise, as before
            self.assertTrue(noise(out_now=set())["noise"])               # WR1 expected back: noise
            again = noise(out_now={"WR1"})
            self.assertEqual(again["noise"], [])                         # WR1 out again: counts fully
            self.assertEqual(again["inflated_out_again"], ["WR1"])
            self.assertEqual(noise(attr={"WR1"})["noise"], [])           # d.out_now works the same
        with mock.patch.object(model, "NOISE_IF_BACK_ONLY", False):
            self.assertTrue(noise(out_now={"WR1"})["noise"])             # the old rule, behind the flag
        with mock.patch.object(model, "NOISE_IF_BACK_ONLY_POS", ("RB",)):
            self.assertTrue(noise(out_now={"WR1"})["noise"])             # a position not switched on
        self.assertEqual(noise(out_now={"WR1"})["noise"], [])            # as merged: on for WR

    def test_half_weight_games_are_not_flagged_as_left_out(self):
        """Rule 3's games count at NOISE_WEIGHT, so no "left out of averages" flag (owner, 4 Dec 2026)."""
        src = (Path(__file__).resolve().parent.parent / "scripts" / "model.py").read_text()
        self.assertNotIn("left out of averages", src)
        self.assertNotIn('"code": "noise"', src)

    def test_out_now_from_statuses(self):
        """Rule 3's out_now on the board: Sleeper's statuses live (ruled out or Doubtful: status.out_now;
        every status is in tests/test_switch_board.py), the report in a replay."""
        from types import SimpleNamespace
        live = SimpleNamespace(injury_source="sleeper", id_map={"1": "g1", "2": "g2", "3": "g3", "4": "g4"},
                               sleeper_players={"1": {"injury_status": "Out"}, "2": {"injury_status": "Questionable"},
                                                "3": {"injury_status": "IR"}, "4": {"injury_status": "Doubtful"}},
                               injuries=[], week=12)
        self.assertEqual(model.out_now_from_statuses(live, SimpleNamespace()), {"g1", "g3", "g4"})
        rep = SimpleNamespace(injury_source="nflverse", sleeper_players={}, week=11,
                              injuries=[{"week": "11", "report_status": "Out", "gsis_id": "a"},
                                        {"week": "11", "report_status": "Questionable", "gsis_id": "b"},
                                        {"week": "10", "report_status": "Out", "gsis_id": "c"}])
        self.assertEqual(model.out_now_from_statuses(rep, SimpleNamespace()), {"a"})
        # Gone for good: a teammate now on another team (traded) or none (released) counts as out,
        # one still on his team doesn't (synthetic teams and players).
        bt = {("AAA", 9): [{"player_id": "t1"}, {"player_id": "t2"}, {"player_id": "t3"}],
              ("AAA", 10): [{"player_id": "t1"}]}
        moved = SimpleNamespace(injury_source="sleeper", id_map={"1": "t1", "2": "t2", "3": "t3"},
                                sleeper_players={"1": {"team": "AAA"}, "2": {"team": "BBB"}, "3": {"team": None}},
                                injuries=[], week=12)
        self.assertEqual(model.out_now_from_statuses(moved, SimpleNamespace(by_team_week=bt)), {"t2", "t3"})

    def test_previous_season_fills_thin_window_at_half_weight(self):
        ctx = Ctx(fixtures.inputs())
        sp = ctx.inp.sleeper_players["8"]  # one 2026 game
        prof = ctx.profile("8", sp)
        r = prof["role"]
        self.assertTrue(r["used_prev_season"])
        self.assertEqual([g["season"] for g in r["window"]], [2026, 2025, 2025, 2025])
        self.assertEqual(r["weights"], [4, 1.5, 1.0, 0.5])


class Rules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = board()
        cls.p = {p["id"]: p for p in cls.b["players"]}

    def codes(self, pid):
        return [f["code"] for f in self.p[pid]["flags"]]

    def test_rule1_window_is_last_four_healthy_weighted(self):
        ctx = Ctx(fixtures.inputs())
        r = role(ctx.cur, fixtures.GSIS["6"], "Quest Foxtrot", "BBB")
        self.assertEqual([g["week"] for g in r["window"]], [4, 3, 2, 1])
        expected = (4 * 8 / 33 + 3 * 9 / 32 + 2 * 7 / 30 + 1 * 8 / 31) / 10
        self.assertAlmostEqual(r["share"], expected, places=2)

    def test_rule2_third_receiver_on_big_favourite(self):
        self.assertEqual(self.p["3"]["spread"], 8.0)
        self.assertIn("volume_risk", self.codes("3"))
        self.assertNotIn("volume_risk", self.codes("1"))

    def test_rule1_receiver_share_blends_the_whole_season(self):
        """A WR/TE target share is 75% his season so far, 25% the recent window
        (reports/qb_change.md: better in all six seasons 2021-26)."""
        ctx = Ctx(fixtures.inputs())
        sp = ctx.inp.sleeper_players["1"]
        blended = ctx.profile("1", sp)["role"]["share"]
        with mock.patch.object(model, "SEASON_SHARE_BLEND", 0.0):
            recent = Ctx(fixtures.inputs()).profile("1", sp)["role"]["share"]
        games = [g for g in ctx.profile("1", sp)["role"]["games"] if g["healthy"]]
        w = [model.NOISE_WEIGHT if g["noise"] else 1.0 for g in games]
        season = sum(x * g["share"] for x, g in zip(w, games)) / sum(w)
        self.assertAlmostEqual(blended, 0.25 * recent + 0.75 * season, places=6)

    def test_rule1_season_share_switch_is_off(self):
        """The research switch (reports/research_recency_weight.md) ships at today's rule: WR and TE only, from
        the first healthy game; a back's shares and every carry share stay on the recent window."""
        self.assertEqual(model.SEASON_SHARE_POS, ("WR", "TE"))
        self.assertEqual(model.SEASON_SHARE_MIN_GAMES, 1)
        self.assertEqual(model.season_share_weight("WR", 1), model.SEASON_SHARE_BLEND)
        self.assertEqual(model.season_share_weight("TE", 9), model.SEASON_SHARE_BLEND)
        self.assertEqual(model.season_share_weight("RB", 9), 0.0)
        self.assertEqual(model.season_share_weight("WR", 0), 0.0)     # no game this season: nothing to blend
        self.assertEqual(model.season_share_weight(None, 9), 0.0)
        ctx = Ctx(fixtures.inputs())
        sp = ctx.inp.sleeper_players["8"]                              # one 2026 game: blended today
        r = ctx.profile("8", sp)["role"]
        self.assertEqual(sum(1 for g in r["games"] if g["healthy"] and g["season"] == 2026), 1)
        with mock.patch.object(model, "SEASON_SHARE_BLEND", 0.0):
            recent = Ctx(fixtures.inputs()).profile("8", sp)["role"]["share"]
        season = next(g["share"] for g in r["games"] if g["healthy"] and g["season"] == 2026)
        self.assertNotAlmostEqual(recent, season, places=3)
        self.assertAlmostEqual(r["share"], 0.25 * recent + 0.75 * season, places=6)
        back = ctx.profile("5", ctx.inp.sleeper_players["5"])["role"]  # an RB: the window alone
        w = back["weights"]
        self.assertAlmostEqual(back["share"], sum(k * g["share"] for k, g in zip(w, back["window"])) / sum(w), places=9)

    def test_rule1_season_share_switch_on(self):
        """Both settings moved (from 4 healthy season games; RB added to show the position set works): under 4
        games the window alone; from 4 the blend, for a back's target share as well; carry shares never blend."""
        on = {"SEASON_SHARE_POS": ("RB", "WR", "TE"), "SEASON_SHARE_MIN_GAMES": 4}
        with mock.patch.multiple(model, **on):
            self.assertEqual(model.season_share_weight("WR", 3), 0.0)
            self.assertEqual(model.season_share_weight("WR", 4), model.SEASON_SHARE_BLEND)
            self.assertEqual(model.season_share_weight("RB", 4), model.SEASON_SHARE_BLEND)
            ctx = Ctx(fixtures.inputs())
            thin = ctx.profile("8", ctx.inp.sleeper_players["8"])["role"]      # one 2026 game: the window alone
            w = thin["weights"]
            self.assertAlmostEqual(thin["share"], sum(k * g["share"] for k, g in zip(w, thin["window"])) / sum(w), places=9)
            full = ctx.profile("1", ctx.inp.sleeper_players["1"])["role"]      # four 2026 games: as today
            back = ctx.profile("5", ctx.inp.sleeper_players["5"])["role"]
        base = Ctx(fixtures.inputs())
        self.assertAlmostEqual(full["share"], base.profile("1", base.inp.sleeper_players["1"])["role"]["share"], places=9)
        b0 = base.profile("5", base.inp.sleeper_players["5"])["role"]
        games = [g for g in b0["games"] if g["healthy"] and g["season"] == 2026]
        self.assertGreaterEqual(len(games), 4)
        nw = [model.NOISE_WEIGHT if g["noise"] else 1.0 for g in games]
        season = sum(x * g["share"] for x, g in zip(nw, games)) / sum(nw)
        self.assertAlmostEqual(back["share"], 0.25 * b0["share"] + 0.75 * season, places=9)
        self.assertAlmostEqual(back["carry_share"], b0["carry_share"], places=9)

    def test_rule3_big_pass_game_down_weighted(self):
        """A 45+ pass game stays in the window at NOISE_WEIGHT of a normal game's weight."""
        p = self.p["1"]
        self.assertIn(3, p["window_weeks"])
        i3, i4 = p["window_weeks"].index(3), p["window_weeks"].index(4)
        self.assertLess(p["window_weights"][i3], p["window_weights"][i4] * model.NOISE_WEIGHT * 1.6)
        self.assertNotIn("noise", self.codes("1"))                 # half weight, not "left out": no flag
        self.assertIn(3, [e["week"] for e in p["excluded_games"]])  # the data stays
        with mock.patch.object(model, "NOISE_WEIGHT", 0.0):      # 0 = left out, as before
            old = next(x for x in build_board(fixtures.inputs())["players"] if x["id"] == "1")
        self.assertNotIn(3, old["window_weeks"])

    def test_rule4_left_hurt_game_left_out(self):
        # Deuce played 30% in Week 2 and missed Week 3.
        self.assertNotIn(2, self.p["2"]["window_weeks"])
        self.assertNotIn(3, self.p["2"]["window_weeks"])

    def test_rule4_injury_flags(self):
        self.assertIn("injury", self.codes("6"))
        self.assertNotIn("reaggravation", self.codes("6"))  # hamstring: no flag (owner, 4 Dec 2026)
        self.assertNotIn("reaggravation", self.codes("9"))
        self.assertEqual(self.p["9"]["suggested"], "bench")  # Out never starts

    def test_rule5_late_swap_finds_monday_backup(self):
        sw = next(s for s in self.b["late_swap"] if s["player_id"] == "6")
        self.assertEqual(sw["backup"]["weekday_et"], "Monday")
        self.assertIn("swap in", sw["text"])

    def test_rule5_never_picks_a_backup_who_locks_first(self):
        # Flip Week 5: AAA-BBB on Monday night, CCC-DDD on Thursday. Quest (BBB) is
        # now the late game, and Rookie (DDD, Thursday) would lock before Quest's
        # inactives, so he must not be the backup even though he projects higher
        # than Trey (AAA, same Monday game).
        inp = fixtures.inputs()
        for g in inp.schedule:
            if g["season"] == "2026" and g["week"] == "5":
                if g["home_team"] == "AAA":
                    g.update(gameday="2026-10-12", weekday="Monday", gametime="20:15")
                else:
                    g.update(gameday="2026-10-08", weekday="Thursday", gametime="20:15")
        b = build_board(inp)
        sw = next(s for s in b["late_swap"] if s["player_id"] == "6")
        self.assertIsNotNone(sw["backup"])
        self.assertNotEqual(sw["backup"]["name"], "Rookie Hotel Jr.")
        self.assertEqual(sw["backup"]["weekday_et"], "Monday")

    def test_rule6_bye_clash_and_playoffs(self):
        clash = next(c for c in self.b["byes"]["clashes"] if c["week"] == 14)
        self.assertIn("Ace Alpha", clash["players"])
        row = next(r for r in self.b["byes"]["rows"] if r["player_id"] == "1")
        self.assertEqual([c["week"] for c in row["playoffs"]], [15, 16, 17])

    def test_rule7_sources_and_news(self):
        for p in self.b["players"]:
            self.assertTrue(p["news_url"].startswith("https://"))

    def test_lineup_fills_every_slot_with_eligible_players(self):
        slots = [s for s in fixtures.LEAGUE["roster_positions"] if s != "BN"]
        self.assertEqual([x["slot"] for x in self.b["lineup"]], slots)
        used = [x["player_id"] for x in self.b["lineup"]]
        self.assertNotIn(None, used)
        self.assertEqual(len(used), len(set(used)))
        for x in self.b["lineup"]:
            pos = self.p[x["player_id"]]["pos"]
            self.assertTrue(LU.can_start(pos, x["slot"]), x)

    def test_unmatched_player_is_not_benched(self):
        # The QB has no nflverse rows: flagged, but still starts.
        self.assertIn("unmatched", self.codes("11"))
        self.assertEqual(self.b["lineup"][0]["player_id"], "11")

    def test_stale_id_map_falls_back_to_name_match(self):
        inp = fixtures.inputs()
        inp.id_map = {"8": "00-9999999"}  # wrong id: no stats under it
        b = build_board(inp)
        rookie = next(p for p in b["players"] if p["id"] == "8")
        self.assertIn(4, rookie["window_weeks"])  # still found his Week 4 game by name
        self.assertNotIn("unmatched", [f["code"] for f in rookie["flags"]])

    def test_known_player_without_games_is_inactive_not_unmatched(self):
        inp = fixtures.inputs()
        inp.id_map = {"11": "00-9999998"}  # we know who he is, he just hasn't played
        b = build_board(inp)
        qb = next(p for p in b["players"] if p["id"] == "11")
        codes = [f["code"] for f in qb["flags"]]
        self.assertIn("inactive", codes)
        self.assertNotIn("unmatched", codes)

    def test_future_weeks_use_proxy_lines(self):
        ctx = Ctx(fixtures.inputs())
        spread, total, proxy = ctx.cur.lines("AAA", 9)
        self.assertTrue(proxy)
        self.assertIsNotNone(spread)
        self.assertGreater(total, 0)
        spread, total, proxy = ctx.cur.lines("AAA", 5)
        self.assertFalse(proxy)
        self.assertEqual((spread, total), (8.0, 48.0))

    def test_bye_week_has_no_projection(self):
        p = board(week=14)
        ace = next(x for x in p["players"] if x["id"] == "1")
        self.assertTrue(ace["bye"])
        self.assertIsNone(ace["exp_pts"])
        self.assertNotIn("1", [x["player_id"] for x in p["lineup"]])


class Scoring(unittest.TestCase):
    def test_kicker_distance_points(self):
        row = {k: "0" for k in ("fg_made_0_19", "fg_made_20_29", "fg_made_30_39", "fg_made_40_49",
                                "fg_made_50_59", "fg_made_60_", "fg_missed", "pat_made", "pat_missed")}
        row.update(fg_made_30_39="1", fg_made_40_49="1", fg_made_50_59="1", fg_missed="1", pat_made="2")
        self.assertEqual(kdef.kicker_points(row, fixtures.SCORING), 3 + 4 + 5 - 1 + 2)

    def test_defense_points_allowed_tiers(self):
        row = {k: "0" for k in ("def_sacks", "def_interceptions", "fumble_recovery_opp", "def_fumbles_forced",
                                "def_tds", "special_teams_tds", "def_safeties", "def_punt_blocks", "def_fg_blocks")}
        self.assertEqual(kdef.defense_points(row, None, 0, fixtures.SCORING), 10)
        self.assertEqual(kdef.defense_points(row, None, 40, fixtures.SCORING), -4)
        row.update(def_sacks="3", def_interceptions="1")
        self.assertEqual(kdef.defense_points(row, None, 17, fixtures.SCORING), 3 + 2 + 2)

    def test_return_yards_score(self):
        r = fixtures._stat_row(2026, 1, "20", "BBB", 0, 0, 150)
        self.assertAlmostEqual(model.return_points(r, fixtures.SCORING), 10.0)


class Waivers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = board()
        cls.w = cls.b["waivers"]

    def test_next_run_is_wednesday_7am_pacific(self):
        t = self.w["timing"]
        self.assertEqual(t["main_day_pt"], "Wed")
        self.assertEqual(t["next_run_sast"], "Wed 14 Oct 16:06")  # PDT: 07:06 PT = 16:06 SAST

    def test_targets_pair_with_drops_and_respect_budget(self):
        self.assertTrue(self.w["targets"])
        mine = set(fixtures.MY_ROSTER)
        for t in self.w["targets"]:
            self.assertNotIn(t["player_id"], mine)
            self.assertIn(t["drop"]["player_id"], mine)
            self.assertGreaterEqual(t["gain"], waivers.MIN_GAIN)
            self.assertLessEqual(t["bid"]["suggested"], self.w["faab_left"])
            self.assertGreaterEqual(t["bid"]["suggested"], 0)

    def test_bid_is_zero_for_small_gain_and_capped(self):
        ctx = Ctx(fixtures.inputs())
        bm = waivers.BidModel(ctx, fixtures.waiver_context(ctx.inp.now)["history"], 250, 2)
        self.assertEqual(bm.suggest("WR", 5.0, 0.1, 48, 100, {})["suggested"], 0)
        self.assertLessEqual(bm.suggest("WR", 5.0, 9.0, 3, 100, {})["suggested"], 3)
        empty = waivers.BidModel(ctx, [], 250, 2).suggest("WR", 5.0, 9.0, 48, 100, {})
        self.assertEqual(empty["suggested"], 0)

    def test_drop_keeps_lineup_minimums(self):
        for d in self.w["drop_candidates"]:
            self.assertNotEqual(d["pos"], "TE")  # only one healthy TE on the roster

    def test_free_agent_locks_after_kickoff(self):
        ctx = Ctx(fixtures.inputs())
        tm = self.w["timing"]
        late = datetime(2026, 10, 12, 4, 0, tzinfo=timezone.utc)  # after BBB's Week 5 kickoff
        self.assertEqual(waivers.availability(ctx, "BBB", "20", [], tm, late)["status"], "waivers")

    def test_everyone_on_waivers_from_the_weeks_last_game_to_the_next_run(self):
        """After the last game of a week nobody is free: every add is a claim until
        the next waiver run, whatever team he plays for."""
        from types import SimpleNamespace
        utc = timezone.utc
        games = {("AAA", 11): {"kickoff": datetime(2026, 11, 19, 1, 15, tzinfo=utc)},   # Thursday
                 ("BBB", 11): {"kickoff": datetime(2026, 11, 24, 1, 15, tzinfo=utc)},   # Monday night
                 ("AAA", 12): {"kickoff": datetime(2026, 11, 27, 1, 15, tzinfo=utc)},
                 ("BBB", 12): {"kickoff": datetime(2026, 11, 30, 18, 0, tzinfo=utc)}}
        ctx = SimpleNamespace(cur=SimpleNamespace(games=games))
        tm = {"last_run_utc": "2026-11-22T15:06:00Z", "next_run_sast": "Wed 25 Nov 17:06"}
        tue = datetime(2026, 11, 24, 22, 0, tzinfo=utc)
        a = waivers.availability(ctx, "AAA", "20", [], tm, tue)   # his game was last Thursday
        self.assertEqual(a["status"], "waivers")
        self.assertIn("last game", a["why"])
        after = {"last_run_utc": "2026-11-25T15:06:00Z", "next_run_sast": "Thu 26 Nov 17:06"}
        thu = datetime(2026, 11, 26, 9, 0, tzinfo=utc)          # after the run, before Week 12 starts
        self.assertEqual(waivers.availability(ctx, "AAA", "20", [], after, thu)["status"], "free_agent")

    def test_daily_waivers_no_free_agents_and_runs_before_kickoff(self):
        """Daily waivers (Sleeper setting): nobody is a free agent; a claim helps this
        week only at runs before his game kicks off."""
        from types import SimpleNamespace
        utc = timezone.utc
        games = {("AAA", 12): {"kickoff": datetime(2026, 11, 27, 1, 15, tzinfo=utc)},   # Thu night (Fri UTC)
                 ("BBB", 12): {"kickoff": datetime(2026, 11, 29, 18, 0, tzinfo=utc)}}   # Sunday
        ctx = SimpleNamespace(cur=SimpleNamespace(games=games))
        runs = ["2026-11-25T15:06:00Z", "2026-11-26T15:06:00Z", "2026-11-27T15:06:00Z", "2026-11-28T15:06:00Z"]
        tm = {"daily": True, "runs_utc": runs, "runs_sast": ["Wed", "Thu", "Fri", "Sat"],
              "last_run_utc": "2026-11-22T15:06:00Z", "next_run_sast": "Wed"}
        now = datetime(2026, 11, 25, 10, 0, tzinfo=utc)
        thu = waivers.availability(ctx, "AAA", "1", [], tm, now)
        sun = waivers.availability(ctx, "BBB", "2", [], tm, now)
        self.assertEqual((thu["status"], sun["status"]), ("waivers", "waivers"))
        self.assertEqual(thu["runs_utc"], runs[:2])          # Wed and Thu runs before his Thursday night game
        self.assertEqual(sun["runs_utc"], runs)              # every run before Sunday
        # Game day: after that day's run he's a free add until kickoff.
        tm_sun = {**tm, "runs_utc": runs + ["2026-11-29T15:06:00Z"], "runs_sast": tm["runs_sast"] + ["Sun"]}
        sun_eve = datetime(2026, 11, 29, 16, 0, tzinfo=utc)
        free = waivers.availability(ctx, "BBB", "2", [], {**tm_sun, "last_run_utc": "2026-11-29T15:06:00Z",
                                                           "runs_utc": []}, sun_eve)
        self.assertEqual(free["status"], "free_agent")
        before_run = waivers.availability(ctx, "BBB", "2", [], tm_sun, now)
        self.assertEqual(before_run["status"], "waivers")
        self.assertIsNotNone(before_run["free_from_sast"])
        after_ko = waivers.availability(ctx, "AAA", "1", [], {**tm_sun, "last_run_utc": "2026-11-26T15:06:00Z",
                                                              "runs_utc": []}, datetime(2026, 11, 27, 2, 0, tzinfo=utc))
        self.assertEqual(after_ko["status"], "waivers")      # his game has started: not a free add

    def test_later_runs_retry_claims_still_in_time_and_list_alternatives(self):
        runs = ["r1", "r2", "r3"]
        out = {"timing": {"daily": True, "runs_utc": runs, "runs_sast": ["Wed", "Thu", "Fri"]}, "kicker": {}, "defense": {}}
        early = {"runs_utc": ["r1"]}
        late = {"runs_utc": ["r1", "r2", "r3"]}
        steps = [{"kind": "claim", "add": {"id": "A", "name": "Early"}, "bid": 5, "drop": {"name": "D1"}},
                 {"kind": "claim", "add": {"id": "B", "name": "Late"}, "bid": 3, "drop": {"name": "D2"}}]
        rows = [{"player_id": "A", "availability": early}, {"player_id": "B", "availability": late},
                {"player_id": "C", "name": "Alt", "pos": "WR", "team": "X", "gain": 2.0, "availability": late,
                 "bid": {"suggested": 2}, "drop": {"name": "D3"}, "importance": {"class": "starter now", "why": "starts"}},
                {"player_id": "E", "name": "Bench", "pos": "WR", "team": "X", "gain": 3.0, "availability": late,
                 "bid": {"suggested": 1}, "drop": {"name": "D3"}, "importance": {"class": "bench"}}]
        lr = waivers.later_runs(out, steps, rows)
        self.assertEqual(lr[0]["run_sast"], "Thu")
        self.assertEqual([x["name"] for x in lr[0]["retry"]], ["Late"])
        self.assertEqual(lr[0]["too_late"], ["Early"])
        self.assertEqual([x["name"] for x in lr[0]["alternatives"]], ["Alt"])   # bench players aren't offered
        self.assertEqual(waivers.later_runs({"timing": {"daily": False, "runs_utc": runs}}, steps, rows), [])

    def test_kdef_blocks_present(self):
        for block in ("kicker", "defense"):
            self.assertTrue(self.w[block]["advice"])

    def test_defense_stream_record(self):
        """The Defense card carries how streaming has gone in the backtest; a season
        under 50% or without points gained is flagged weak. Missing report: nothing."""
        import tempfile
        rep = {"2025": {"streams": {"model": {"streams": 37, "stream_hit_rate": 0.757, "points_per_roster_week": 0.711}}},
               "2026": {"streams": {"model": {"streams": 26, "stream_hit_rate": 0.423, "points_per_roster_week": -0.019}}},
               "bar": {}}
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "kdef_qb.json"
            f.write_text(json.dumps(rep))
            r = waivers.stream_record("DEF", path=f)
            self.assertTrue(r["weak"])
            self.assertEqual(r["season"], 2026)
            self.assertIn("42%", r["text"])
            self.assertIn("76% in 2025", r["text"])
            self.assertFalse(waivers.stream_record("DEF", 2025, path=f)["weak"])
            self.assertIsNone(waivers.stream_record("K", path=f))
            self.assertIsNone(waivers.stream_record("DEF", path=Path(d) / "missing.json"))


class LikeForLike(unittest.TestCase):
    """A waiver target and the drop he'd replace are valued the same way (owner, 1 Dec 2026: "drop
    Etienne for Sampson makes no sense"). Etienne's weeks came from our own model (next week run on
    that game); Sampson's, as a free agent, from the volume model's weeks x k (matrix.scale, clipped
    0.5-1.5), the method tested worst for later weeks (reports/research_later_weeks.md): 12.0 a week
    for a back our model has at 9.8 this week. Both now go through model.Ctx.skill_ros_live."""

    @staticmethod
    def fake_values(week, wk):
        """Our model: the rostered WR "3" at 9 a week, free agent WR "20" at 7 (lower), everyone else 14.
        "20"'s base (the volume model's number in his row) is far under his volume model's weeks, as
        Sampson's was, so the old path's k clips at 1.5 and lifts his weeks over the drop's."""
        out = {}
        for pid, (_, pos, _) in fixtures.PLAYERS.items():
            if pos not in ("RB", "WR", "TE"):
                continue
            v = {"3": 9.0, "20": 7.0}.get(pid, 14.0)
            out[pid] = {"healthy": v, "mean": v, "p_play": 1.0, "value": v, "own": v, "sleeper": v,
                        "neutral": v if week == wk else None, "base": 2.0 if pid == "20" else v,
                        "intercept": 0.0, "design": "own model", "factors": []}
        return out

    def test_target_and_drop_valued_alike(self):
        inp = fixtures.inputs()
        inp.matrix = object()
        wk = inp.week
        ctx = Ctx(inp)
        with mock.patch("matrix.live", side_effect=lambda U, s, w, sp=None: (self.fake_values(w, wk), {})):
            b = build_board(inp, ctx)
        # The free agent our model has lower is never a pickup over him.
        w = b["waivers"]
        self.assertIn("3", [d["player_id"] for d in w["drop_candidates"]])
        self.assertNotIn("20", [t["player_id"] for t in w["targets"]],
                         [(t["name"], t["ros"], t["drop"]["name"], t["drop"]["ros"]) for t in w["targets"]])
        me = next(p for p in b["players"] if p["id"] == "3")
        self.assertEqual(me["ros"].get("later"), "own_neutral")
        # Same numbers from our model, same weeks: rostered or free.
        a = ctx.skill_ros_live(ctx.profile("3", inp.sleeper_players["3"]), "3", wk)["weekly"]
        f = ctx.skill_ros_live(ctx.profile("20", inp.sleeper_players["20"]), "20", wk)["weekly"]
        self.assertTrue(all(v == 9.0 for v in a.values() if v is not None), a)
        self.assertTrue(all(v == 7.0 for v in f.values() if v is not None), f)

    def test_game_over_counts_from_next_week(self):
        """A claim only helps this week if it lands before his game (rule 8). Sampson "started for you
        this week" on the Monday after his Week 12 game: once his game has kicked off, he and the drop
        are compared from next week, and this week is no start."""
        late = datetime(2026, 10, 12, 4, 0, tzinfo=timezone.utc)   # BBB played Sunday; CCC plays Monday
        inp = fixtures.inputs()
        inp.now = late
        b = build_board(inp)
        wk = b["week"]
        rows = {t["team"]: t for t in b["waivers"]["targets"]}
        lima = rows["BBB"]
        self.assertEqual(lima["ros_from_week"], wk + 1)
        self.assertNotIn(wk, lima["importance"]["start_weeks"])
        self.assertTrue(any("compared from Week" in n for n in lima["notes"]))
        # The CCC back ("21") is no row since 11 Dec 2026 (he'd only be injury depth: an add counts only
        # if he plays for me); that he still counts from this week is helps_this_week's, checked below.
        if "CCC" in rows:
            self.assertEqual(rows["CCC"]["ros_from_week"], wk)        # free add before Monday's kickoff
        ctx = Ctx(fixtures.inputs())
        tm = {"runs_utc": ["2026-10-14T14:06:00Z"]}
        self.assertFalse(waivers.helps_this_week(ctx, "BBB", wk, {"status": "free_agent"}, tm, late))
        self.assertTrue(waivers.helps_this_week(ctx, "CCC", wk, {"status": "free_agent"}, tm, late))
        self.assertFalse(waivers.helps_this_week(ctx, "CCC", wk, {"status": "waivers"}, tm, late))   # run after his game
        self.assertTrue(waivers.helps_this_week(ctx, "CCC", wk, {"status": "waivers"},
                                                {"runs_utc": ["2026-10-12T14:06:00Z"]}, late))


class ClaimPlan(unittest.TestCase):
    """Rule 8 as a set of Sleeper claims: highest bid processed first, and once a
    drop player is gone the remaining claims with that drop fail."""

    @staticmethod
    def cand(pid, name, wk, ros, status="waivers", po=7.0, opp="XXX"):
        return {"player_id": pid, "name": name, "team": pid, "this_week": wk, "ros": ros, "playoff_avg": po,
                "opp": opp, "availability": {"status": status}}

    def block(self, fa_week=None):
        # Each stream clears STREAM_GAIN over Tampa (7.8), the switch claimed above it: a stream is
        # measured on the roster after the steps before it (one DEF slot is never counted twice).
        stream = [self.cand("WAS", "Washington", 9.6, 6.6), self.cand("NYG", "Giants", 9.6, 6.4),
                  self.cand("NYJ", "Jets", 9.4, 5.5)]
        if fa_week is not None:
            stream.append(self.cand("CLE", "Cleveland", fa_week, 7.2, status="free_agent", po=7.6))
        return {"mine": {"id": "KC", "name": "Chiefs", "this_week": 4.7, "ros": 6.4, "playoff_avg": 7.2},
                "stream": stream, "pivot": [self.cand("TB", "Tampa", 7.8, 7.8)],
                "advice": [{"kind": "stream", "player_id": "WAS"}, {"kind": "pivot", "player_id": "TB"}]}

    market = {"uncontested": {"n": 20, "median": 1, "max": 10}, "contested": {"n": 20, "median": 8, "p75": 11, "max": 18}}
    drops = [{"player_id": "12", "name": "Warren", "pos": "TE", "ros": 7.8}, {"player_id": "13", "name": "Flournoy", "pos": "WR", "ros": 8.2}]

    def test_market_splits_contested_from_uncontested(self):
        sps = {}
        tx = [{"type": "waiver", "leg": 8, "status": "complete", "adds": {"HOU": 1}, "settings": {"waiver_bid": 17}},
              {"type": "waiver", "leg": 8, "status": "failed", "adds": {"HOU": 2}, "settings": {"waiver_bid": 11}},
              {"type": "waiver", "leg": 9, "status": "complete", "adds": {"NO": 3}, "settings": {"waiver_bid": 1}},
              {"type": "free_agent", "leg": 9, "status": "complete", "adds": {"GB": 3}}]
        m = waivers.kdef_market(tx, "DEF", sps)
        self.assertEqual(m["contested"]["max"], 17)
        self.assertEqual(m["uncontested"]["median"], 1)
        self.assertEqual((m["contested"]["n"], m["uncontested"]["n"]), (1, 1))

    def test_stack_bids_descend_on_one_drop_and_pivot_bids_to_win(self):
        used = {"12"}  # Warren already goes in a skill-player claim
        p = waivers.claim_plan(self.block(), "DEF", self.market, 48, self.drops, used, self.block()["stream"], "Wed")
        st = p["steps"]
        self.assertEqual(st[0]["add"]["name"], "Tampa")
        self.assertEqual(st[0]["drop"]["id"], "KC")
        self.assertEqual(st[0]["bid"], 19)  # over every contested claim (18), capped at 40% of $48
        stack = [x for x in st[1:] if x["kind"] == "claim"]
        self.assertEqual([x["add"]["name"] for x in stack], ["Washington", "Giants", "Jets"])
        self.assertEqual({x["drop"]["name"] for x in stack}, {"Flournoy"})
        bids = [x["bid"] for x in stack]
        self.assertEqual(bids, sorted(bids, reverse=True))
        self.assertEqual(len(set(bids)), len(bids))          # strictly descending: tried in order
        self.assertTrue(all(b < st[0]["bid"] for b in bids))
        self.assertEqual([x["fallback_of"] for x in stack], [None, 2, 3])

    def test_free_agent_close_to_the_best_claim_is_taken_now(self):
        blk = self.block(fa_week=9.4)
        p = waivers.claim_plan(blk, "DEF", self.market, 48, self.drops, {"12"}, blk["stream"], "Wed")
        kinds = [(x["kind"], x["add"]["name"]) for x in p["steps"]]
        self.assertEqual(kinds, [("claim", "Tampa"), ("now", "Cleveland")])
        self.assertEqual([a["add"] for a in p["alternatives"]], ["Washington", "Giants", "Jets"])
        far = self.block(fa_week=8.5)   # 1.1 behind the best claim: the stack stays, Cleveland is the last resort
        p2 = waivers.claim_plan(far, "DEF", self.market, 48, self.drops, {"12"}, far["stream"], "Wed")
        self.assertEqual(p2["steps"][-1]["add"]["name"], "Cleveland")
        self.assertIsNotNone(p2["steps"][-1]["fallback_of"])

    def test_stream_never_drops_a_real_contributor(self):
        """A one-week stream may only drop a bench player worth no more than the best
        target still on waivers (Etienne, 10.6 a week, is not dropped for a DEF stream)."""
        drops = [{"player_id": "13", "name": "Etienne", "pos": "RB", "ros": 10.6}]
        p = waivers.claim_plan(self.block(), "DEF", self.market, 48, drops, set(), self.block()["stream"], "Wed",
                               replace_ros=10.0)
        self.assertEqual([x["add"]["name"] for x in p["steps"]], ["Tampa"])
        ok = waivers.claim_plan(self.block(), "DEF", self.market, 48, drops, set(), self.block()["stream"], "Wed",
                                replace_ros=11.0)
        self.assertEqual(len(ok["steps"]), 4)

    def test_bids_never_exceed_faab(self):
        p = waivers.claim_plan(self.block(), "DEF", self.market, 5, self.drops, {"12"}, self.block()["stream"], "Wed")
        self.assertLessEqual(p["steps"][0]["bid"], 2)        # 40% of $5
        self.assertTrue(all((x["bid"] or 0) <= 5 for x in p["steps"]))

    def test_outcomes_pick_the_better_defense(self):
        blk = self.block(fa_week=9.4)
        p = waivers.claim_plan(blk, "DEF", self.market, 48, self.drops, {"12"}, blk["stream"], "Wed")
        out = waivers.def_outcomes(blk, p["steps"])
        self.assertEqual({o["start_def"] for o in out}, {"Cleveland"})
        self.assertEqual(len(out), 2)  # Tampa wins / fails

    def test_board_carries_a_plan(self):
        w = board()["waivers"]
        self.assertIn("plan", w)
        self.assertNotIn("error", w["plan"])


class Accuracy(unittest.TestCase):
    def test_accuracy_block_compares_on_the_same_games(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "design_selection.json").write_text(json.dumps({
                "confirm_season": 2026, "confirm_weeks": "2-10", "choice": {"WR": "all", "QB": "own"},
                "confirm": {"all": {"WR": {"n": 10, "mae": 4.96}}, "own": {"WR": {"mae": 5.07}, "QB": {"n": 5, "mae": 8.39}},
                            "raw_sleeper": {"WR": {"mae": 5.08}, "QB": {"mae": 8.03}}}}))
            a = model.accuracy_block(2026, root)
            self.assertEqual(a["weeks"], "2-10")
            self.assertAlmostEqual(a["positions"]["WR"]["pct_better"], 2.4)
            self.assertFalse(a["positions"]["QB"]["uses_sleeper"])
            self.assertLess(a["positions"]["QB"]["pct_better"], 0)   # ours, even when behind, and said so
            self.assertNotIn("own_model_pct_pooled", a["positions"]["WR"])   # no own_model.json: nothing claimed
            (root / "own_model.json").write_text(json.dumps({"tables": {"own_model_vs_sleeper": {
                "WR": {"seasons": {"2026": {"pct": 0.0163}}, "pooled": {"pct": 0.0193, "z": 4.3}}}}}))
            a = model.accuracy_block(2026, root)
            self.assertAlmostEqual(a["positions"]["WR"]["own_model_pct"], 1.6)
            self.assertAlmostEqual(a["positions"]["WR"]["own_model_pct_pooled"], 1.9)
            self.assertNotIn("own_model_pct", a["positions"]["QB"])
            self.assertIsNone(model.accuracy_block(2026, root / "missing"))

    def test_no_position_runs_on_sleepers_number_alone(self):
        """Our prediction at every position: a Sleeper-only design is never chosen."""
        sel = json.loads((Path(__file__).resolve().parent.parent / "reports" / "design_selection.json").read_text())
        self.assertFalse({d.split("+")[0] for d in sel["choice"].values()} & {"raw_sleeper", "sleeper"})
        import protocol  # stdlib only (select_design itself needs numpy, which CI doesn't install)
        self.assertEqual(protocol.SLEEPER_ONLY, {"raw_sleeper", "sleeper"})
        mae = {"raw_sleeper": {2024: 4.0, 2025: 4.0}, "sleeper": {2024: 4.1, 2025: 4.1},
               "all": {2024: 4.5, 2025: 4.5}, "own": {2024: 4.6, 2025: 4.6}}
        pick = protocol.choose(mae, {}, [2024, 2025], list(mae), 2026)["choice"]
        self.assertEqual(pick, "all")   # Sleeper's number is best here, and still never chosen


class Resilience(unittest.TestCase):
    def test_waivers_crash_keeps_board(self):
        with mock.patch("waivers.build", side_effect=RuntimeError("boom")):
            b = board()
        self.assertIsNone(b["waivers"])
        self.assertTrue(any("Waivers view unavailable" in w for w in b["warnings"]))
        self.assertTrue(b["lineup"])

    def test_kdef_crash_keeps_board(self):
        with mock.patch("kdef.KickerModel", side_effect=ValueError("bad fit")):
            b = board()
        self.assertTrue(any("Kicker and defense" in w for w in b["warnings"]))
        k = next(p for p in b["players"] if p["pos"] == "K")
        self.assertIsNone(k["exp_pts"])
        self.assertTrue(b["lineup"])

    def test_missing_snaps_and_injuries(self):
        inp = fixtures.inputs()
        inp.snaps, inp.injuries = [], []
        b = build_board(inp)
        self.assertTrue(b["lineup"])

    def test_fit_with_no_samples_uses_defaults(self):
        self.assertIsNone(model.wls([], [], []))
        inp = fixtures.inputs(week=2)
        inp.history = {}
        b = build_board(inp)  # Week 2, no history: K/DEF fits have nothing to learn from
        self.assertTrue(b["lineup"])
        self.assertIsNotNone(b["model"]["defense"])

    def test_no_history(self):
        inp = fixtures.inputs()
        inp.history = {}
        b = build_board(inp)
        self.assertEqual(b["model"]["seasons"], [2026])

    def test_empty_starters_and_unknown_player(self):
        inp = fixtures.inputs()
        inp.starters = []
        inp.roster_players = inp.roster_players + ["99999"]  # not in Sleeper's player list
        b = build_board(inp)
        self.assertTrue(any(x["player_id"] for x in b["lineup"]))


class BoardContract(unittest.TestCase):
    """The page reads these fields: if one disappears or changes type the page breaks."""

    def test_board_shape(self):
        b = json.loads(json.dumps(board()))  # must be JSON-serialisable
        for key in ("season", "week", "generated_at", "team", "first_lock_utc", "sources", "players", "lineup",
                    "late_swap", "byes", "waivers", "warnings", "model"):
            self.assertIn(key, b)
        for p in b["players"]:
            for key in ("id", "name", "pos", "team", "slot", "opp", "home", "kickoff_utc", "spread", "total",
                        "implied", "injury", "news_url", "flags", "exp_targets", "exp_pts", "share_l4",
                        "recent_pts", "ros", "suggested"):
                self.assertIn(key, p, key)
            self.assertIn("status", p["injury"])
            for f in p["flags"]:
                self.assertIn(f["level"], ("high", "medium", "info"))
        for row in b["byes"]["rows"]:
            self.assertEqual(len(row["cells"]), len(b["byes"]["weeks"]))
        w = b["waivers"]
        for key in ("timing", "faab_left", "budget", "avg_faab_left", "league", "targets", "drop_candidates",
                    "kicker", "defense", "bid_model"):
            self.assertIn(key, w)
        for t in w["targets"]:
            for key in ("name", "pos", "team", "share_l4", "this_week", "ros", "playoff_avg", "bye",
                        "playoff_opps", "drop", "gain", "notes", "availability", "bid", "news_url"):
                self.assertIn(key, t, key)
            for key in ("suggested", "likely", "range", "comparables", "outbid_by"):
                self.assertIn(key, t["bid"], key)

    def test_replay_like_board_has_no_waivers(self):
        b = board(with_waivers=False)
        self.assertIsNone(b["waivers"])
        self.assertEqual(b["warnings"], [])


class BidValue(unittest.TestCase):
    """How much a pickup is worth to MY lineup (scripts/bid_value.py): a starter is
    worth far more than a bench player with the same rest of season, an empty
    lineup slot raises the value, and the bid never exceeds value or FAAB."""
    market = {"likely": 7, "p25": 3, "p75": 12, "p90": 20}
    repl = {"RB": 9.0, "WR": 9.0, "TE": 6.0}   # still on waivers in later weeks

    def imp(self, roster, cand=None, faab=48, market=None, drop="b1", **kw):
        import bid_value
        return bid_value.importance(roster, cand or fixtures.bid_cand(pts=10.0), drop, fixtures.BID_SLOTS, 12, faab,
                                    market or self.market, playoff_prob=0.5, replacement=self.repl, **kw)

    def test_starter_worth_far_more_than_bench_player_with_same_ros(self):
        starter = self.imp(fixtures.bid_roster())            # 10 a week over a 6-7 point flex
        bench = self.imp(fixtures.bid_roster(deep=True))     # same 10 a week behind 16+ starters
        self.assertEqual(starter["class"], "starter now")
        self.assertEqual(starter["start_weeks"], list(range(12, 18)))
        self.assertEqual(bench["class"], "bench")
        self.assertEqual(bench["start_weeks"], [])
        # 3x (it was 4x): the simulation's hazard is now the delivery factor (one table, Dec 2026:
        # skill 0.08-0.15 a week against 0.06-0.14), so depth behind starters is worth a little more.
        self.assertGreater(starter["value_dollars"], 3 * max(bench["value_dollars"], 1))
        self.assertLessEqual(bench["suggested"], 1)          # whatever similar players cost
        self.assertGreater(starter["suggested"], self.market["likely"])
        self.assertIn("w3", " ".join(starter["replaces_now"]))   # over the lineup player, not the drop

    def test_empty_lineup_slot_raises_value_and_bid(self):
        normal = self.imp(fixtures.bid_roster(deep=True), drop=None)
        crisis = self.imp(fixtures.bid_roster(deep=True, rb_out=True), drop=None)   # no RB can play this week or next
        self.assertTrue(crisis["need"])
        self.assertEqual(crisis["need_weeks"], [12])        # next week a waiver pickup could fill it
        self.assertEqual(crisis["pts_over_lineup_week"], 10.0)   # the whole slot over an empty one
        self.assertGreater(crisis["value_dollars"], normal["value_dollars"] + 5)
        self.assertGreater(crisis["suggested"], self.market["p75"])   # bid to win a bidding war
        self.assertLessEqual(crisis["suggested"], crisis["value_dollars"])

    def test_value_and_bid_never_exceed_faab(self):
        for faab in (0, 3, 48):
            x = self.imp(fixtures.bid_roster(rb_out=True), faab=faab, market={"likely": 30, "p25": 20, "p75": 60, "p90": 90})
            self.assertLessEqual(x["value_dollars"], faab)
            self.assertLessEqual(x["suggested"], faab)
            self.assertGreaterEqual(x["suggested"], 0)

    def test_below_market_is_a_low_or_skip_suggestion(self):
        import bid_value
        sug, verdict, why = bid_value.suggest_bid(3.0, {"likely": 7, "p75": 12, "p90": 20}, 48, "starter now")
        self.assertLessEqual(sug, 1)
        self.assertEqual(verdict, "below market")
        self.assertIn("$7", why)
        self.assertEqual(bid_value.suggest_bid(0.4, {"likely": 7}, 48, "bench")[:2], (0, "skip"))
        # Above market: enough to win (over the 75th percentile), capped at value.
        self.assertEqual(bid_value.suggest_bid(30.0, {"likely": 7, "p75": 12, "p90": 20}, 48, "starter now")[0], 13)
        self.assertEqual(bid_value.suggest_bid(10.0, {"likely": 7, "p75": 12, "p90": 20}, 48, "starter now")[0], 10)

    def test_money_has_no_value_after_the_season(self):
        import bid_value
        w = bid_value.week_weights(1, playoff_prob=1.0)
        self.assertEqual(max(w), 17)
        # The owner's baseline: about $15 a starter-week at the start of a season.
        self.assertAlmostEqual(bid_value.dollars_per_week(250, bid_value.week_weights(1, playoff_prob=2 / 3)), 250 / 17, 0)
        self.assertGreater(bid_value.dollars_per_week(48, bid_value.week_weights(16)),
                           bid_value.dollars_per_week(48, bid_value.week_weights(12)))
        self.assertEqual(bid_value.dollars_per_week(48, {}), 0.0)

    def test_point_in_time(self):
        import bid_value
        rows = [{"season": 2026, "leg": 5, "pos": "RB", "value": 10.0, "frac": 0.05},
                {"season": 2026, "leg": 6, "pos": "RB", "value": 10.0, "frac": 0.50},   # the same run
                {"season": 2026, "leg": 7, "pos": "RB", "value": 10.0, "frac": 0.90}]   # later
        m = bid_value.market_before(rows, 2026, 6, "RB", 10.0, 100.0)
        self.assertEqual(m["n"], 1)
        self.assertEqual(m["likely"], 5.0)
        # Past weeks in a roster's weekly values are ignored.
        r = fixtures.bid_roster()
        for p in r:
            p["weekly"][11] = 99.0
        x = self.imp(r)
        self.assertEqual([y["week"] for y in x["weeks"]], list(range(12, 18)))
        self.assertEqual(x["value_dollars"], self.imp(fixtures.bid_roster())["value_dollars"])

    def test_same_answer_every_run(self):
        self.assertEqual(self.imp(fixtures.bid_roster()), self.imp(fixtures.bid_roster()))

    def test_board_targets_carry_importance_and_bids_follow_it(self):
        w = board()["waivers"]
        self.assertIn("bid_value", w)
        for t in w["targets"]:
            imp = t["importance"]
            for key in ("class", "start_weeks", "pts_over_lineup", "value_dollars", "market_likely", "suggested", "why"):
                self.assertIn(key, imp, key)
            self.assertIn(imp["class"], ("starter now", "starter soon", "future", "bench"))
            self.assertLessEqual(imp["value_dollars"], w["faab_left"])
            self.assertEqual(t["bid"]["suggested"], imp["suggested"])
            self.assertIn("market_suggested", t["bid"])
        for s_ in w["plan"]["steps"]:
            if s_["add"]["pos"] in ("RB", "WR", "TE") and s_.get("importance"):
                self.assertNotEqual(s_["importance"]["class"], "bench")
        json.dumps(w)


class SectionWarningsReachTheBoard(unittest.TestCase):
    """A section that fails softly says so on the page. waivers.build appends to inp.warnings while
    the board is being built; build_board once kept a private copy of that list, so the line was
    lost (code review 30 Nov 2026)."""

    def build(self):
        inp = fixtures.inputs()
        with mock.patch("waivers.returns_context", side_effect=RuntimeError("no report")):
            return inp, build_board(inp)

    def test_a_waivers_warning_is_on_the_board(self):
        inp, board = self.build()
        hit = [w for w in board["warnings"] if w.startswith("Return timelines unavailable")]
        self.assertEqual(len(hit), 1, board["warnings"])
        self.assertIs(board["warnings"], inp.warnings)

    def test_a_clean_build_has_no_such_warning_and_callers_keep_their_list(self):
        inp = fixtures.inputs()
        mine = inp.warnings
        mine.append("from the caller")
        board = build_board(inp)
        self.assertIn("from the caller", board["warnings"])
        self.assertFalse([w for w in board["warnings"] if w.startswith("Return timelines")])
        # The caller's own list is not written to: another team's board starts from it.
        self.assertEqual(mine, ["from the caller"])


if __name__ == "__main__":
    unittest.main()


class SpareKdef(unittest.TestCase):
    """Two rostered defenses: the spare is worth only what it adds over the kept one."""

    class _Ctx:
        ros = model.Ctx.ros

    def _def(self, pid, weekly, slot="BN"):
        r = model.Ctx.ros(None, weekly)
        return {"id": pid, "name": pid, "pos": "DEF", "slot": slot, "on_ir": False, "flags": [],
                "exp_pts": weekly.get(12), "ros": {**r, "weekly": weekly}}

    def test_spare_is_worth_its_edge_over_the_kept_one(self):
        cle = self._def("CLE", {12: 8.9, 13: 4.7, 14: 6.9, 15: 6.7, 16: 8.0, 17: 8.4}, "DEF")
        tb = self._def("TB", {12: 7.8, 13: 9.2, 14: 8.4, 15: 8.1, 16: 7.3, 17: 6.5})
        out = waivers.spare_kdef(self._Ctx(), [cle, tb], 12)
        self.assertEqual([p["id"] for p in out], ["CLE"])          # TB kept: better rest of season
        self.assertLess(out[0]["ros"]["value"], 1.0)              # only his edge (Weeks 12, 16, 17)
        self.assertGreater(out[0]["ros"]["value"], 0.0)
        self.assertEqual(out[0]["ros"]["gross"], cle["ros"]["value"])
        self.assertTrue(any(f["code"] == "spare" for f in out[0]["flags"]))
        self.assertEqual(cle["ros"]["value"], model.Ctx.ros(None, cle["ros"]["weekly"])["value"])  # not mutated

    def test_one_defense_is_never_a_spare(self):
        tb = self._def("TB", {12: 7.8, 13: 9.2})
        self.assertEqual(waivers.spare_kdef(self._Ctx(), [tb], 12), [])

    def test_lineup_starts_the_better_rostered_defense(self):
        a = {"id": "A", "pos": "DEF", "exp_pts": 7.0}
        b = {"id": "B", "pos": "DEF", "exp_pts": 9.0}
        self.assertGreater(model._score(b, {"A"}), model._score(a, {"A"}))      # 2 points better: start B
        b["exp_pts"] = 7.3
        self.assertGreater(model._score(a, {"A"}), model._score(b, {"A"}))      # within 0.5: keep Sleeper's


class Spikes(unittest.TestCase):
    """Could spike (scripts/spikes.py): free agents whose role just changed, with a reason each."""

    @staticmethod
    def g(snap, share=0.1, carry=0.0, played=True, healthy=True):
        return {"played": played, "healthy": healthy, "snap": snap, "share": share, "carry_share": carry}

    def cand(self, **kw):
        c = {"id": "1", "name": "Free Agent", "pos": "WR", "team": "LV", "ros": 6.0, "this_week": 6.5,
             "games": [self.g(0.55, 0.12), self.g(0.52, 0.11), self.g(0.50, 0.12), self.g(0.51, 0.10)],
             "mates_out": [], "new_qb": None, "trending": None}
        c.update(kw)
        return c

    def test_quiet_player_is_not_listed(self):
        import spikes
        self.assertEqual(spikes.rank([self.cand()]), [])
        self.assertEqual(spikes.rank([self.cand(pos="K")]), [])

    def test_each_trigger_with_its_reason(self):
        import spikes
        snap = self.cand(id="s", games=[self.g(0.74, 0.12)] + [self.g(0.50, 0.12)] * 3)
        usage = self.cand(id="u", pos="RB", games=[self.g(0.6, 0.05, 0.45), self.g(0.6, 0.05, 0.40)] + [self.g(0.6, 0.05, 0.20)] * 3)
        mate = self.cand(id="m", mates_out=[{"name": "Brock Bowers", "share": 0.24, "status": "out"},
                                            {"name": "Small Role", "share": 0.05, "status": "out"}])
        qb = self.cand(id="q", new_qb="Geno Smith")
        rows = {r["player_id"]: r for r in spikes.rank([snap, usage, mate, qb])}
        self.assertIn("Snap share 74% last game, up from 50%", rows["s"]["reasons"])
        self.assertIn("carries", rows["u"]["why"])
        self.assertIn("Brock Bowers (24% of the targets) is out", rows["m"]["why"])
        self.assertNotIn("Small Role", " ".join(rows["m"]["reasons"]))   # under 15% of the targets: not a core role
        self.assertIn("New QB: Geno Smith starts", rows["q"]["reasons"])
        self.assertIn("55%", rows["s"]["history"])                        # WR snap step-up (reports/own_model.md)
        self.assertIn("65%", rows["u"]["history"])                        # RB usage step-up
        for r in rows.values():
            self.assertTrue(r["why"] and r["history"])

    def test_ranking_and_trending(self):
        import spikes
        both = self.cand(id="b", games=[self.g(0.80, 0.30), self.g(0.75, 0.28)] + [self.g(0.50, 0.12)] * 3)
        one = self.cand(id="o", games=[self.g(0.74, 0.12)] + [self.g(0.50, 0.12)] * 3)
        buzz = self.cand(id="t", trending=1500)          # a little market buzz alone isn't a reason
        hot = self.cand(id="h", trending=9000)           # a lot is, ranked last among real signs
        rows = spikes.rank([one, buzz, hot, both])
        ids = [r["player_id"] for r in rows]
        self.assertEqual(ids[0], "b")                    # two signs beat one
        self.assertNotIn("t", ids)
        self.assertIn("h", ids)
        self.assertEqual(ids[-1], "h")
        self.assertLessEqual(len(spikes.rank([both] * 20)), spikes.MAX_ROWS)
        # An unhealthy last game (left hurt) doesn't count as a snap step-up.
        hurt = self.cand(id="x", games=[self.g(0.9, 0.3, healthy=False)] + [self.g(0.50, 0.12)] * 3)
        self.assertEqual(spikes.rank([hurt]), [])

    def test_mates_out_from_team_shares(self):
        import spikes

        class D:
            team = {("LV", w): {"tgt": 30.0, "car": 25.0} for w in range(1, 12)}
            by_team_week = {("LV", w): [{"player_id": "g1", "targets": 8, "carries": 0}, {"player_id": "g2", "targets": 2, "carries": 0},
                                        {"player_id": "g3", "targets": 1, "carries": 15}] for w in range(1, 12)}

            @staticmethod
            def gsis_for(sp):
                return sp.get("gsis")
        sps = {"p1": {"full_name": "Brock Bowers", "team": "LV", "position": "TE", "injury_status": "Out", "gsis": "g1"},
               "p2": {"full_name": "Depth Guy", "team": "LV", "position": "WR", "injury_status": "IR", "gsis": "g2"},
               "p3": {"full_name": "Lead Back", "team": "LV", "position": "RB", "injury_status": "Questionable", "gsis": "g3"}}
        cache = {}
        rec = spikes.mates_out(D, sps, "LV", "WR", 12, "me", lambda t: t, cache)
        self.assertEqual({m["name"] for m in rec}, {"Brock Bowers", "Depth Guy"})
        self.assertAlmostEqual(next(m for m in rec if m["name"] == "Brock Bowers")["share"], 8 / 30, places=2)
        # Questionable isn't out: a doubt row (the key-teammate-in-doubt sign, never the teammate-out one).
        backs = spikes.mates_out(D, sps, "LV", "RB", 12, "me", lambda t: t, cache)
        self.assertEqual([(m["name"], m.get("doubt")) for m in backs], [("Lead Back", "questionable")])
        self.assertEqual(spikes.key_mates({"pos": "RB", "mates_out": backs}), [])

    def test_traded_wr1_is_a_key_teammate_out(self):
        """Audit P5, rule 3: a teammate traded or released this season is gone for good and counts as
        out, by the shared rule (model.out_now_from_statuses, read as d.out_now), so his group's free
        agents surface in key_mate_out."""
        import types

        import model as M
        import spikes

        class D:
            team = {("LV", w): {"tgt": 30.0, "car": 25.0} for w in range(1, 12)}
            by_team_week = {("LV", w): [{"player_id": "g1", "targets": 8, "carries": 0},
                                        {"player_id": "g2", "targets": 2, "carries": 0},
                                        {"player_id": "g4", "targets": 7, "carries": 0},
                                        {"player_id": "g3", "targets": 1, "carries": 15}] for w in range(1, 12)}
            id_map = {}

            @staticmethod
            def gsis_for(sp):
                return sp.get("gsis")
        sps = {"p1": {"full_name": "Traded Wideout", "team": "BUF", "position": "WR", "injury_status": None, "gsis": "g1"},
               "p4": {"full_name": "Released Wideout", "team": None, "position": "WR", "injury_status": None, "gsis": "g4"},
               "p2": {"full_name": "Depth Guy", "team": "LV", "position": "WR", "injury_status": None, "gsis": "g2"},
               "p3": {"full_name": "Lead Back", "team": "LV", "position": "RB", "injury_status": None, "gsis": "g3"},
               "p5": {"full_name": "Never Here", "team": "KC", "position": "WR", "injury_status": None, "gsis": "g5"}}
        for k, v in sps.items():
            v["gsis_id"] = v["gsis"]
        inp = types.SimpleNamespace(injury_source="sleeper", sleeper_players=sps, id_map={}, week=12, injuries=[])
        D.out_now = M.out_now_from_statuses(inp, D)
        self.assertEqual({"g1", "g4"} & D.out_now, {"g1", "g4"})
        rec = {m["name"]: m for m in spikes.mates_out(D, sps, "LV", "WR", 12, "p2", lambda t: t, {}, live=True)}
        self.assertEqual(set(rec), {"Traded Wideout", "Released Wideout"})
        self.assertEqual(rec["Traded Wideout"]["status"], "now with BUF (gone for good)")
        self.assertEqual(rec["Released Wideout"]["status"], "no longer with the team (gone for good)")
        self.assertAlmostEqual(rec["Traded Wideout"]["share"], 8 / 30, places=2)
        # Without the rule-3 set (no statuses), a player off the team isn't counted out.
        # A replay (not Sleeper's live statuses) reads today's teams for a past week: no gone path.
        self.assertEqual(spikes.mates_out(D, sps, "LV", "WR", 12, "p2", lambda t: t, {}), [])
        D.out_now = None
        self.assertEqual(spikes.mates_out(D, sps, "LV", "WR", 12, "p2", lambda t: t, {}, live=True), [])
        D.out_now = M.out_now_from_statuses(inp, D)
        # His group's free agents surface as key-teammate-out beneficiaries.
        mates = spikes.mates_out(D, sps, "LV", "WR", 12, "p2", lambda t: t, {}, live=True)
        prof = {"pos": "WR", "team": "LV", "role": {"games": []}}
        c = spikes.candidate("p2", "Depth Guy", prof, {"value": 4.0}, {"exp_pts": 6.0}, None, mates, None, True, None)
        rows = spikes.rank([c])
        row = next(r for r in rows if r["player_id"] == "p2")
        self.assertIsNotNone(row["key_mate_out"])
        self.assertIn(row["key_mate_out"]["name"], {"Traded Wideout", "Released Wideout"})
        self.assertIn("gone for good", row["key_mate_out"]["status"])

    def test_on_the_board(self):
        w = build_board(fixtures.inputs())["waivers"]
        self.assertIn("spikes", w)
        self.assertIsInstance(w["spikes"], list)
        json.dumps(w["spikes"])


class Coming(unittest.TestCase):
    """Coming weeks (scripts/coming.py): what each position needs week by week from byes and injuries."""

    def board(self):
        cells = lambda bye: [{"week": w, "bye": w == bye, "opp": None if w == bye else "KC"} for w in range(13, 18)]  # noqa: E731
        rows = [("q1", "QB", True, 14), ("r1", "RB", True, 15), ("r2", "RB", False, 0), ("w1", "WR", True, 14),
                ("w2", "WR", True, 16), ("w3", "WR", True, 0), ("t1", "TE", True, 0), ("k1", "K", True, 0),
                ("d1", "DEF", True, 0), ("w4", "WR", False, 0), ("ir", "WR", False, 0)]
        players = [{"id": pid, "pos": pos, "slot": "IR" if pid == "ir" else "BN", "injury": {"status": "Out"} if pid == "w3" else
                    {"status": "IR"} if pid == "ir" else {}} for pid, pos, _, _ in rows]
        return {"week": 13, "players": players,
                "lineup": [{"slot": s} for s in ("QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF")],
                "byes": {"weeks": list(range(13, 18)), "rows": [{"player_id": pid, "name": pid.upper(), "pos": pos, "starter": st,
                                                                  "cells": cells(bye)} for pid, pos, st, bye in rows]}}

    def test_needs_by_week(self):
        import coming
        c = coming.coming_block(self.board())
        wk = {w["week"]: w for w in c["weeks"]}
        pos = lambda w, p: next(x for x in wk[w]["positions"] if x["pos"] == p)  # noqa: E731
        self.assertEqual(pos(14, "QB")["state"], "short")                 # the only QB on bye
        self.assertEqual(pos(14, "QB")["out"], ["Q1"])
        self.assertTrue(wk[14]["short"])
        self.assertIn("Need 1 QB", wk[14]["text"])
        self.assertEqual(pos(13, "WR")["have"], 3)                         # w3 Out this week, IR player never counts
        self.assertEqual(pos(15, "WR")["have"], 4)                         # w3 back next week
        self.assertEqual(pos(15, "RB")["have"], 1)                         # r1 on bye
        self.assertFalse(wk[16]["short"])
        self.assertTrue(wk[15]["playoff"])
        self.assertTrue(c["summary"].startswith("Week 14"))
        # Flex: RB+WR+TE left after the base slots.
        self.assertEqual(pos(13, "FLEX")["have"], 1 + 1)                   # r2 and one spare WR
        self.assertEqual(pos(13, "FLEX")["state"], "thin")
        po = {r["name"]: r for r in c["playoffs"]}
        self.assertEqual([o["opp"] for o in po["W2"]["opps"]], ["KC", None, "KC"])
        self.assertTrue(c["playoffs"][0]["starter"])

    def test_on_the_board(self):
        b = build_board(fixtures.inputs())
        c = b.get("coming")
        self.assertTrue(c and c["weeks"] and c["summary"])
        self.assertIsNone(__import__("coming").coming_block({"byes": {}}))


class PlayedGames(unittest.TestCase):
    """Players whose game has kicked off are locked where I set them, with Sleeper's points."""

    def test_locked_starter_stays_and_known_score_is_fixed(self):
        a = {"id": "A", "pos": "WR", "exp_pts": 5.0, "injury": {"status": None}, "on_ir": False, "bye": False, "slot": "WR"}
        b = {"id": "B", "pos": "WR", "exp_pts": 15.0, "injury": {"status": None}, "on_ir": False, "bye": False, "slot": "BN"}
        lu = model._fill([a, b], ["WR"], {"A"}, fixed={0: "A"}, exclude=set())
        self.assertEqual(lu, [("WR", "A")])                 # locked in: B can't replace him
        lu = model._fill([a, b], ["WR"], {"A"}, fixed={}, exclude={"B"})
        self.assertEqual(lu, [("WR", "A")])                 # B locked on the bench

    def test_sim_uses_final_scores(self):
        import sim
        p = sim.board_player({"id": "A", "pos": "WR", "exp_pts": 10.0, "mean_pts": 11.0, "p_play": 1.0,
                              "game_state": "final", "actual_pts": 24.5, "team": "CHI", "opp": "DET"})
        self.assertEqual(p["actual"], 24.5)
        live = sim.board_player({"id": "A", "pos": "WR", "exp_pts": 10.0, "p_play": 1.0,
                                 "game_state": "live", "actual_pts": 3.0, "team": "CHI", "opp": "DET"})
        self.assertNotIn("actual", live)                    # still playing: keep the projection


class PreKickoffProjection(unittest.TestCase):
    """Point-in-time or nothing (owner, 1 Dec 2026): Strange had a projection at kickoff in Week 12,
    got hurt in the game and was ruled out; the page then showed him as 0 projected. Once a game
    has kicked off, its players keep the projection, chance of playing and range known before it."""

    KO = "2026-10-11T17:00:00Z"            # fixture Week 5: BBB at AAA, Sunday 13:00 ET

    def _inputs(self):
        inp = fixtures.inputs()
        inp.now = datetime(2026, 10, 11, 22, 0, tzinfo=timezone.utc)   # AAA's game is over; CCC's is Monday
        inp.sleeper_players["4"].update(injury_status="Out", injury_body_part="Concussion")  # hurt in the game
        inp.sleeper_players["2"].update(injury_status="Out", injury_body_part="Ankle")       # out before it
        return inp

    def _entry(self, exp, healthy, pp, published="2026-10-11T16:47:00Z"):
        return {"name": "x", "pos": "TE", "team": "AAA", "kickoff_utc": self.KO, "exp_pts": exp,
                "healthy_pts": healthy, "mean_pts": healthy + 0.6, "p_play": pp, "sleeper_pts": 10.7,
                "own_pts": 9.1, "range": {"p10": 3.2, "p50": 9.7, "p90": 20.1}, "published_at": published,
                "frozen": True}

    def test_ledger_entry_published_before_kickoff_is_shown(self):
        inp = self._inputs()
        inp.published = {"4": self._entry(10.0, 10.0, 1.0), "2": self._entry(0.0, 8.0, 0.0)}
        b = build_board(inp)
        p = {x["id"]: x for x in b["players"]}
        self.assertTrue(p["4"]["locked"])
        self.assertEqual((p["4"]["exp_pts"], p["4"]["p_play"], p["4"]["healthy_pts"]), (10.0, 1.0, 10.0))
        self.assertEqual(p["4"]["range"], {"p10": 3.2, "p50": 9.7, "p90": 20.1})
        self.assertEqual(p["4"]["pregame"]["source"], "ledger")
        self.assertEqual(p["4"]["sleeper_pts"], 10.7)                           # Sleeper's line as shown then
        old = {k: v for k, v in self._entry(10.0, 10.0, 1.0).items() if k != "sleeper_pts"}  # recorded before 1 Dec
        q = {"id": "4", "sleeper_pts": 0.0, "flags": []}
        model.use_published(q, old)
        self.assertIsNone(q["sleeper_pts"])          # not today's stripped line
        self.assertEqual((p["2"]["exp_pts"], p["2"]["p_play"]), (0.0, 0.0))   # out before kickoff: still 0
        self.assertNotIn("pregame", p["7"])                                    # Monday's game: not started

    def test_published_factor_table_comes_back_rank_safe(self):
        """A ledger entry frozen before own_model.rank_safe (it may hold a rank input's value) comes
        back onto the board with the value and rank label gone, its points kept."""
        import own_model as OM
        e = dict(self._entry(10.0, 10.0, 1.0), matrix={"intercept": 4.0, "factors": [
            {"factor": "ecr_wk_inv", "label": "Expert rank this week (1/rank)", "value": 0.0714, "points": 0.9},
            {"factor": "implied", "label": "Team implied points", "value": 24.5, "points": 1.1}]})
        q = {"id": "4", "flags": [], "matrix": {"factors": [], "intercept": 0.0}}
        self.assertTrue(model.use_published(q, e))
        f = q["matrix"]["factors"]
        self.assertEqual(f[0], {"factor": "ecr_wk_inv", "label": OM.RANK_LABEL, "points": 0.9})
        self.assertEqual(f[1]["value"], 24.5)
        self.assertEqual(e["matrix"]["factors"][0]["value"], 0.0714)      # the ledger's entry is not edited

    def test_entry_first_recorded_after_kickoff_is_not_used(self):
        p = {"id": "4", "exp_pts": 0.0, "p_play": 0.0, "flags": []}
        self.assertFalse(model.use_published(p, self._entry(0.0, 9.0, 0.0, published="2026-10-11T18:10:00Z")))
        self.assertEqual(p["exp_pts"], 0.0)
        self.assertFalse(model.use_published(p, None))

    def test_recomputed_without_todays_statuses_when_the_ledger_lacks_him(self):
        """No ledger entry: the decision matrix is re-run for games under way with Sleeper's statuses
        left out for their players (the week's pre-game report stands), before the live run."""
        inp = self._inputs()
        inp.matrix = object()
        calls = []
        now_vals = {"4": {"healthy": 9.6, "p_play": 0.0, "value": 0.0, "base": 8.9, "intercept": 9.0, "factors": []},
                    "2": {"healthy": 7.0, "p_play": 0.0, "value": 0.0, "base": 6.0, "intercept": 9.0, "factors": []}}
        pre_vals = {"4": {"healthy": 9.6, "p_play": 1.0, "value": 9.6, "base": 8.9, "intercept": 9.0, "factors": []},
                    "2": {"healthy": 7.0, "p_play": 0.0, "value": 0.0, "base": 6.0, "intercept": 9.0, "factors": []}}

        def fake_live(U, season, week, sleeper_players=None):
            calls.append("live")
            return now_vals, {"rows": 1, "importance": {}, "choice": {}}

        def fake_pre(U, season, week, sleeper_players, locked_teams):
            calls.append("pregame")
            self.assertEqual(locked_teams, {"AAA", "BBB"})
            return pre_vals
        with mock.patch("matrix.live", side_effect=fake_live), mock.patch("matrix.live_pregame", side_effect=fake_pre):
            b = build_board(inp)
        p = {x["id"]: x for x in b["players"]}
        self.assertEqual(calls[:2], ["pregame", "live"])   # before live(): the QB context keeps statuses it saw
        self.assertEqual((p["4"]["exp_pts"], p["4"]["p_play"]), (9.6, 1.0))
        self.assertEqual(p["4"]["pregame"]["source"], "recomputed")
        self.assertEqual(p["2"]["exp_pts"], 0.0)            # ruled out before kickoff stays 0

    def test_replay_and_unstarted_weeks_run_no_extra_pass(self):
        inp = fixtures.inputs()          # Friday before Week 5: nothing has kicked off
        inp.matrix = object()
        with mock.patch("matrix.live", return_value=({}, {})), mock.patch("matrix.live_pregame") as pre:
            build_board(inp)
        pre.assert_not_called()

    def test_sleeper_projection_line_is_kept_from_before_kickoff(self):
        """Sleeper strips a player's projection once he's ruled out, also for a game already played
        (Strange's Week 12 line became {"adp_dd_ppr": 1000}). The line served before kickoff stands."""
        import actuals
        ko = {"JAX": datetime(2026, 11, 29, 18, 0, tzinfo=timezone.utc)}
        line = {"pts_ppr": 10.7, "rec": 4.2}
        store = {}
        before = datetime(2026, 11, 29, 16, 0, tzinfo=timezone.utc)
        after = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
        out = actuals.pregame_records([(before, [{"player_id": "9480", "team": "JAX", "stats": line}])], ko, store)
        self.assertEqual(out[0]["stats"], line)
        out = actuals.pregame_records([(after, [{"player_id": "9480", "team": "JAX", "stats": {"adp_dd_ppr": 1000}},
                                                {"player_id": "77", "team": "JAX", "stats": {"pts_ppr": 3.0}}])],
                                      ko, store)
        got = {r["player_id"]: r["stats"] for r in out}
        self.assertEqual(got["9480"], line)                    # the pre-kickoff line
        self.assertEqual(got["77"], {"pts_ppr": 3.0})          # nothing stored before kickoff: as served
        self.assertNotIn("77", store)                          # a post-kickoff line is never stored
        # A later pre-kickoff line replaces an earlier one (the news moved it), and a line gone from the file stays.
        later = datetime(2026, 11, 29, 17, 30, tzinfo=timezone.utc)
        actuals.pregame_records([(later, [{"player_id": "9480", "team": "JAX", "stats": {"pts_ppr": 9.9}}])], ko, store)
        out = actuals.pregame_records([(after, [])], ko, store)
        self.assertEqual(out[0]["stats"], {"pts_ppr": 9.9})


from datetime import timedelta  # noqa: E402


class LateSwapPlanning(unittest.TestCase):
    """Rule 5: late swaps are planned within the lineup's locks, and several questionable
    starters are planned one after another, so the suggested lineup is one Sleeper accepts
    and every late-swap entry matches it."""

    SLOTS = ["QB", "RB", "WR", "WR", "TE", "FLEX", "FLEX", "K", "DEF"]
    THU = datetime(2026, 11, 26, 1, 15, tzinfo=timezone.utc)
    SUN = datetime(2026, 11, 29, 18, 0, tzinfo=timezone.utc)

    @staticmethod
    def pl(pid, pos, pts, ko, status=None, locked=False):
        return {"id": pid, "name": pid, "pos": pos, "exp_pts": pts, "healthy_pts": pts, "_ko": ko,
                "kickoff_utc": str(ko), "kickoff_sast": str(ko), "weekday_et": "x", "game_id": pid,
                "bye": False, "on_ir": False, "injury": {"status": status}, "locked": locked}

    def plan(self, players, starters, first_lock):
        # The same lock constraints build_board applies to the main lineup.
        locked = {p["id"] for p in players if p["locked"]}
        fixed = {i: pid for i, pid in enumerate(starters) if pid in locked}
        exclude = locked - set(fixed.values())
        lineup = model._fill(players, self.SLOTS, set(starters), fixed=fixed, exclude=exclude)
        swaps, final = model._late_swaps(players, self.SLOTS, lineup, starters, first_lock,
                                         fixed=fixed, exclude=exclude)
        return fixed, swaps, final

    def assert_matches_final(self, swaps, final):
        """Every adopted plan is in the final lineup (his named slot, backup benched), and no
        backup is shared between plans."""
        slot_of = {pid: sl for sl, pid in final if pid}
        adopted = [s for s in swaps if s.get("apply")]
        backups = [s["backup"]["player_id"] for s in adopted]
        self.assertEqual(len(backups), len(set(backups)))
        for s in adopted:
            self.assertEqual(slot_of.get(s["player_id"]), s["backup"]["slot"], s["text"])
            self.assertIn(f"at {s['backup']['slot']}.", s["text"])
            self.assertNotIn(s["backup"]["player_id"], slot_of)
        for s in swaps:
            if s["backup"] and not s.get("apply"):
                self.assertNotIn(s["backup"]["player_id"], backups)

    def test_swap_keeps_locks(self):
        pl, thu, sun = self.pl, self.THU, self.SUN
        players = [pl("qb", "QB", 20, sun), pl("rb1", "RB", 14, sun), pl("wr1", "WR", 13, sun),
                   pl("Q", "WR", 12, sun, "Questionable"), pl("te", "TE", 9, sun),
                   pl("thu_flex", "WR", 8, thu, locked=True), pl("rb2", "RB", 7, sun), pl("k", "K", 8, sun),
                   pl("def", "DEF", 7, sun), pl("thu_bench", "RB", 15, thu, locked=True),
                   pl("b_mon", "WR", 6, sun + timedelta(days=1))]
        starters = ["qb", "rb1", "wr1", "Q", "te", "thu_flex", "rb2", "k", "def"]
        fixed, swaps, final = self.plan(players, starters, thu)
        self.assertNotIn("thu_bench", [pid for _, pid in final])   # locked on the bench: stays there
        for i, pid in fixed.items():
            self.assertEqual(final[i][1], pid)                      # a locked starter keeps his slot
        sw = next(s for s in swaps if s["player_id"] == "Q")
        self.assertTrue(sw["apply"])
        self.assertEqual(sw["backup"]["player_id"], "b_mon")
        self.assertNotEqual(sw["backup"]["slot"], "FLEX")          # the FLEX left is locked
        self.assert_matches_final(swaps, final)

    def test_two_questionable_starters_planned_in_sequence(self):
        pl, sun = self.pl, self.SUN
        late, snf, mon = sun + timedelta(hours=3), sun + timedelta(hours=7), sun + timedelta(days=1)
        players = [pl("qb", "QB", 20, sun), pl("rb1", "RB", 14, sun), pl("Q1", "WR", 13, sun, "Questionable"),
                   pl("wr2", "WR", 12, late), pl("te", "TE", 9, sun), pl("Q2", "RB", 11, sun, "Questionable"),
                   pl("wr3", "WR", 10, snf), pl("k", "K", 8, sun), pl("def", "DEF", 7, sun),
                   pl("bRB", "RB", 6, mon), pl("bWR", "WR", 5.5, snf)]
        starters = ["qb", "rb1", "Q1", "wr2", "te", "Q2", "wr3", "k", "def"]
        _, swaps, final = self.plan(players, starters, sun)
        self.assertEqual(sum(1 for s in swaps if s["apply"]), 2)
        self.assert_matches_final(swaps, final)

    def test_one_late_backup_is_not_shared(self):
        # One later bench player can back up only one questionable starter.
        pl, sun = self.pl, self.SUN
        players = [pl("qb", "QB", 20, sun), pl("rb1", "RB", 14, sun), pl("Q1", "WR", 13, sun, "Questionable"),
                   pl("wr2", "WR", 12, sun), pl("te", "TE", 9, sun), pl("Q2", "WR", 11, sun, "Questionable"),
                   pl("rb2", "RB", 10, sun), pl("k", "K", 8, sun), pl("def", "DEF", 7, sun),
                   pl("bWR", "WR", 6, sun + timedelta(days=1)), pl("early", "RB", 5, self.THU)]
        starters = ["qb", "rb1", "Q1", "wr2", "te", "Q2", "rb2", "k", "def"]
        _, swaps, final = self.plan(players, starters, self.THU)
        self.assertEqual([s["backup"]["player_id"] for s in swaps if s["backup"]].count("bWR"), 1)
        self.assert_matches_final(swaps, final)

    def test_board_late_swaps_match_published_lineup(self):
        b = board()
        slot_of = {r["player_id"]: r["slot"] for r in b["lineup"] if r["player_id"]}
        for s in b["late_swap"]:
            if s["backup"] and s["in_suggested_lineup"] and s["backup"]["cost_pts"] <= 1.0:
                self.assertEqual(slot_of[s["player_id"]], s["backup"]["slot"])
                self.assertNotIn(s["backup"]["player_id"], slot_of)


class LateSwapCoverage(unittest.TestCase):
    """Rule 5 with several questionable players: planned latest kickoff first so every
    player who can have a later backup gets one, no backup is named twice (adopted or not),
    and a player left without one is told who holds the later bench players."""

    pl = staticmethod(LateSwapPlanning.pl)
    SLOTS, SUN, THU = LateSwapPlanning.SLOTS, LateSwapPlanning.SUN, LateSwapPlanning.THU

    def plan(self, players, starters, first_lock):
        return LateSwapPlanning.plan(self, players, starters, first_lock)

    def assert_no_shared_backup(self, swaps):
        backups = [s["backup"]["player_id"] for s in swaps if s["backup"]]
        self.assertEqual(len(backups), len(set(backups)), backups)

    def test_latest_kickoff_chooses_first(self):
        # Q1 (early) could use either late WR, Q2 (night) only the Monday one. Planning Q1 first
        # with his best backup (bA) left Q2 with none, though Q1->bB, Q2->bA covers both.
        pl, sun = self.pl, self.SUN
        late, snf, mon = sun + timedelta(hours=3), sun + timedelta(hours=7), sun + timedelta(days=1)
        players = [pl("qb", "QB", 20, sun), pl("rb1", "RB", 14, sun), pl("Q1", "WR", 13, sun, "Questionable"),
                   pl("wr2", "WR", 12, sun), pl("te", "TE", 9, sun), pl("Q2", "WR", 11, snf, "Questionable"),
                   pl("rb2", "RB", 10, sun), pl("k", "K", 8, sun), pl("def", "DEF", 7, sun),
                   pl("bA", "WR", 6, mon), pl("bB", "WR", 5, late)]
        starters = ["qb", "rb1", "Q1", "wr2", "te", "Q2", "rb2", "k", "def"]
        _, swaps, final = self.plan(players, starters, sun)
        got = {s["player_id"]: s["backup"] and s["backup"]["player_id"] for s in swaps}
        self.assertEqual(got, {"Q1": "bB", "Q2": "bA"})
        self.assertTrue(all(s["apply"] for s in swaps))
        self.assertEqual([s["player_id"] for s in swaps], ["Q1", "Q2"])   # published in roster order
        LateSwapPlanning.assert_matches_final(self, swaps, final)

    def test_no_backup_text_names_the_holder(self):
        # Three questionable starters, one later bench player: two can't have a backup, and
        # the page must not claim nobody kicks off later.
        # The other starters kick off earlier; a questionable player is never anyone's backup.
        pl, sun, ea = self.pl, self.SUN, self.SUN - timedelta(hours=3)
        players = [pl("qb", "QB", 20, ea), pl("rb1", "RB", 14, ea), pl("Q1", "WR", 13, sun, "Questionable"),
                   pl("Q3", "WR", 12, sun, "Questionable"), pl("te", "TE", 9, ea),
                   pl("Q2", "WR", 11, sun, "Questionable"), pl("rb2", "RB", 10, ea), pl("k", "K", 8, ea),
                   pl("def", "DEF", 7, ea), pl("bWR", "WR", 6, sun + timedelta(days=1)),
                   pl("early", "RB", 5, self.THU)]
        starters = ["qb", "rb1", "Q1", "Q3", "te", "Q2", "rb2", "k", "def"]
        _, swaps, final = self.plan(players, starters, self.THU)
        with_b = [s for s in swaps if s["backup"]]
        without = [s for s in swaps if not s["backup"]]
        self.assertEqual((len(with_b), len(without)), (1, 2))
        holder = with_b[0]["name"]
        for s in without:
            self.assertNotIn("no later bench cover", s["text"])
            val = {"Q1": 13.0, "Q2": 11.0, "Q3": 12.0}[s["name"]]
            self.assertEqual(s["text"], f"Start or sit {s['name']} by {model._when(self.THU)}: no late swap left. "
                                        f"{s['name']} {val:.1f} healthy; bWR covers {holder}.")
        self.assert_no_shared_backup(swaps)
        LateSwapPlanning.assert_matches_final(self, swaps, final)

    def test_a_starter_is_not_named_as_the_backup_unless_the_swap_is_adopted(self):
        # The only later player is a Monday starter: benching him costs > 1 point, so neither swap
        # is adopted and he keeps his slot. He is then nobody's backup: "Start Smith; if he's
        # inactive swap in Pickens" was shown with Pickens in the lineup (owner, 1 Dec 2026).
        pl, sun, mon, ea = self.pl, self.SUN, self.SUN + timedelta(days=1), self.SUN - timedelta(hours=3)
        players = [pl("qb", "QB", 20, ea), pl("rb1", "RB", 14, ea), pl("Q1", "WR", 13, sun, "Questionable"),
                   pl("wr2", "WR", 12, ea), pl("te", "TE", 9, ea), pl("Q2", "WR", 11, sun, "Questionable"),
                   pl("M", "WR", 12, mon), pl("k", "K", 8, ea), pl("def", "DEF", 7, ea),
                   pl("early", "RB", 3, self.THU)]
        starters = ["qb", "rb1", "Q1", "wr2", "te", "Q2", "M", "k", "def"]
        _, swaps, final = self.plan(players, starters, self.THU)
        self.assertEqual(len(swaps), 2)
        self.assertFalse(any(s["apply"] for s in swaps))
        self.assertIn("M", [pid for _, pid in final])                  # nothing adopted: M still starts
        for s in swaps:
            self.assertIsNone(s["backup"])                             # a starter is not a backup to name
            self.assertNotIn("swap in", s["text"])
            self.assertEqual(s["later_starter"]["player_id"], "M")
            self.assertGreater(s["later_starter"]["cost_pts"], model.SWAP_MAX_COST)
            self.assertTrue(s["text"].startswith(f"Start or sit {s['name']} by {model._when(self.THU)}: no later bench cover. "),
                            s["text"])
            self.assertTrue(s["text"].endswith(f"; holding M out costs {s['later_starter']['cost_pts']:.1f}."), s["text"])

    def test_the_suggestion_never_names_a_starter_as_the_late_swap(self):
        # The entry the plan above produces (no backup, a later starter noted) reaches the
        # suggestions as "no later backup", with the reason one tap away.
        import suggestions as SG
        entry = {"player_id": "Q1", "name": "Dee Smith", "in_suggested_lineup": True, "kickoff_utc": None,
                 "backup": None, "later_starter": {"player_id": "M", "name": "Gee Pickens", "cost_pts": 4.8},
                 "text": "Start or sit Smith by Sun 20:00: no late swap left. Smith 72% to play, 12.1 healthy; "
                         "holding Pickens out costs 4.8."}      # the card's words (model._late_swaps), within the cap
        out = SG.week_late_swap({"players": [], "late_swap": [entry]})
        self.assertEqual(len(out), 1)
        self.assertIn("no later backup on your bench", out[0]["text"])
        self.assertNotIn("is your late swap", out[0]["text"])
        self.assertIn("holding Pickens out costs 4.8", out[0]["why"])

    def test_a_bench_close_call_keeps_its_lead_in_when_only_a_starter_is_later(self):
        # A questionable player on the bench, close to the weakest starter, whose only later cover
        # already starts: he has no slot to lock, so the text is the close call, not a starter's.
        pl, sun, mon, ea = self.pl, self.SUN, self.SUN + timedelta(days=1), self.SUN - timedelta(hours=3)
        players = [pl("qb", "QB", 20, ea), pl("rb1", "RB", 14, ea), pl("wr1", "WR", 13, ea),
                   pl("wr2", "WR", 12, ea), pl("te", "TE", 9, ea), pl("rb2", "RB", 11, ea),
                   pl("M", "WR", 12, mon), pl("k", "K", 8, ea), pl("def", "DEF", 7, ea),
                   pl("QT", "TE", 8.5, sun, "Questionable")]
        starters = ["qb", "rb1", "wr1", "wr2", "te", "rb2", "M", "k", "def"]
        _, swaps, final = self.plan(players, starters, self.THU)
        sw = next(s for s in swaps if s["player_id"] == "QT")
        self.assertFalse(sw["in_suggested_lineup"])
        self.assertIsNone(sw["backup"])
        self.assertEqual(sw["later_starter"]["player_id"], "M")
        self.assertEqual(sw["text"], "Close call: QT 8.5 healthy vs 9.0 for your weakest starter. "
                                     f"No later bench cover if you start him; holding M out costs {sw['later_starter']['cost_pts']:.1f}.")
        self.assertNotIn("Start or sit", sw["text"])                   # no slot of his to lock
        self.assertNotIn("swap in", sw["text"])
        self.assertIn("M", [pid for _, pid in final])

    def test_a_bench_player_is_named_before_a_costly_starter(self):
        # A later starter and a later bench player both qualify. Benching the starter is no
        # cheaper than a swap may cost, so the bench player is the backup named.
        pl, sun, mon, ea = self.pl, self.SUN, self.SUN + timedelta(days=1), self.SUN - timedelta(hours=3)
        players = [pl("qb", "QB", 20, ea), pl("rb1", "RB", 14, ea), pl("Q1", "WR", 13, sun, "Questionable"),
                   pl("wr2", "WR", 12, ea), pl("te", "TE", 9, ea), pl("rb2", "RB", 11, ea),
                   pl("M", "WR", 12, mon), pl("k", "K", 8, ea), pl("def", "DEF", 7, ea),
                   pl("bMon", "WR", 6, mon)]
        starters = ["qb", "rb1", "Q1", "wr2", "te", "rb2", "M", "k", "def"]
        _, swaps, final = self.plan(players, starters, self.THU)
        sw = next(s for s in swaps if s["player_id"] == "Q1")
        self.assertEqual(sw["backup"]["player_id"], "bMon")
        self.assertIsNone(sw["later_starter"])
        self.assertIn("M", [pid for _, pid in final])
        self.assertIn("swap in bMon", sw["text"])
        self.assertNotIn("Benching", sw["text"])                       # nobody who starts is benched

    def test_a_starter_is_held_when_it_costs_a_point_or_less(self):
        # Benching the later starter for a bench player worth nearly as much is adopted (rule 5):
        # then he is the backup, he is on the bench in the final lineup, and the text says so.
        pl, sun, mon, ea = self.pl, self.SUN, self.SUN + timedelta(days=1), self.SUN - timedelta(hours=3)
        players = [pl("qb", "QB", 20, ea), pl("rb1", "RB", 14, ea), pl("Q1", "WR", 13, sun, "Questionable"),
                   pl("wr2", "WR", 12, ea), pl("te", "TE", 9, ea), pl("rb2", "RB", 11, ea),
                   pl("M", "WR", 10, mon), pl("k", "K", 8, ea), pl("def", "DEF", 7, ea),
                   pl("bEarly", "WR", 9.5, ea)]
        starters = ["qb", "rb1", "Q1", "wr2", "te", "rb2", "M", "k", "def"]
        _, swaps, final = self.plan(players, starters, self.THU)
        sw = next(s for s in swaps if s["player_id"] == "Q1")
        self.assertTrue(sw["apply"])
        self.assertEqual(sw["backup"]["player_id"], "M")
        self.assertNotIn("M", [pid for _, pid in final])               # held on the bench
        self.assertIn("bEarly", [pid for _, pid in final])
        self.assertEqual(sw["text"], "Start Q1 at WR. If he sits, swap in M (10.0, Mon 20:00); benching M costs 0.5; Q1 13.0 healthy.")
        LateSwapPlanning.assert_matches_final(self, swaps, final)

    def test_no_backup_deadline_is_the_next_lock(self):
        # Thursday's game is over: the deadline is the next unlocked kickoff, not Thursday's.
        pl, thu, sun = self.pl, self.THU, self.SUN
        players = [pl("qb", "QB", 20, sun), pl("rb1", "RB", 14, sun), pl("wr1", "WR", 13, sun),
                   pl("Q", "WR", 12, sun + timedelta(hours=3), "Questionable"), pl("te", "TE", 9, sun),
                   pl("thu_flex", "WR", 8, thu, locked=True), pl("rb2", "RB", 7, sun), pl("k", "K", 8, sun),
                   pl("def", "DEF", 7, sun), pl("b_sun", "WR", 6, sun)]
        starters = ["qb", "rb1", "wr1", "Q", "te", "thu_flex", "rb2", "k", "def"]
        _, swaps, _ = self.plan(players, starters, thu)
        sw = next(s for s in swaps if s["player_id"] == "Q")
        self.assertIsNone(sw["backup"])
        self.assertEqual(sw["text"], "Start or sit Q by Sun 20:00: no later bench cover. Q 12.0 healthy.")   # SAST
        self.assertNotIn("Thu", sw["text"])


# ---------------------------------------------------------------------------
# One rest-of-season path (code review 30 Nov 2026, Phase 2a)
# ---------------------------------------------------------------------------
import os  # noqa: E402
import tempfile  # noqa: E402
from types import SimpleNamespace  # noqa: E402


class OneRestOfSeasonPath(unittest.TestCase):
    """One method per quantity: every player's rest of season comes from Ctx.ros_live, whatever his
    position, roster or week (BM-3, BM-4, BM-5 / INF-7 and the verifiers' notes on K/DEF byes and
    games under way). AAA (my QB "11", K "10" and DEF) and BBB are on bye in Week 14."""

    class Proj:
        """qb_proj's projector: the component model's points for a QB's week."""
        COMP = {13: 18.0, 15: 20.0, 16: 22.0, 17: 18.0}

        def project(self, gsis, team, season, w, as_starter=False):
            return {"pts": self.COMP.get(w, 19.0)}

    @staticmethod
    def value(v, base=None, mean=None, neutral=None):
        return {"healthy": v, "mean": v if mean is None else mean, "p_play": 1.0, "value": v, "own": v,
                "sleeper": None, "base": v if base is None else base, "neutral": neutral, "intercept": 0.0,
                "design": "own model", "factors": []}

    @classmethod
    def fake_live(cls, inp, values, calls=None):
        """matrix.live for the fixture league: values(pid, pos, week) -> a value dict or None, for
        every player and defense whose team plays that week (no row on a bye, as matrix.week_rows)."""
        def live(U, season, wk, sleeper_players=None, only=None):
            if calls is not None:
                calls.append(wk)
            out = {}
            for pid in list(fixtures.PLAYERS) + fixtures.TEAMS:
                sp = inp.sleeper_players.get(pid, {})
                pos = sp.get("position") or "DEF"
                team = pid if pos == "DEF" else sp.get("team")
                v = values(pid, pos, wk) if (team, wk) in inp_games(inp) else None
                if v:
                    out[pid] = v
            return out, {"rows": 1, "importance": {}, "choice": {}}
        return live

    def build(self, values, week=fixtures.WEEK, now=None, cache_dir=None, fast=False, calls=None, pregame=None,
              with_waivers=False, prep=None):
        inp = fixtures.inputs(week=week, with_waivers=with_waivers)
        if prep:
            prep(inp)
        inp.matrix = SimpleNamespace(id_map=dict(fixtures.GSIS), f=SimpleNamespace(cache_dir=cache_dir))
        if now:
            inp.now = now
        ctx = Ctx(inp)
        with mock.patch.dict(os.environ, {"FAST_BUILD": "1" if fast else "0"}), \
                mock.patch("matrix.live", side_effect=self.fake_live(inp, values, calls)), \
                mock.patch("matrix.live_pregame", side_effect=lambda *a, **k: dict(pregame or {})), \
                mock.patch("qb_proj.projector_for", return_value=self.Proj()):
            b = build_board(inp, ctx)
            # Every card is the public function's answer, whatever the position.
            # A card on a return curve (waivers.returns_adjust: an absent player, or a fill-in whose
            # starter is coming back) is that answer scaled; it keeps the answer's value beside it.
            # Since the delivery factor (Dec 2026) the invariant holds for a healthy card's if-plays
            # weeks; its ros.weekly is that answer delivered once (waivers.delivered), a DEF's unchanged.
            import fixtures as _fx
            import waivers as _wv
            for p in b["players"]:
                live = ctx.ros_live(p["id"]) if p["ros"] else None
                if p["ros"] and "before_returns" in p["ros"]:
                    want = live if "delivery" not in p["ros"] else _wv.delivered(None, live, p["pos"], b["week"])
                    self.assertEqual(p["ros"]["before_returns"], want["value"], p["name"])
                elif p["ros"]:
                    self.assertEqual(_fx.if_plays_ros(p["ros"]), live, p["name"])
                    self.assertEqual(p["ros"], _wv.delivered(None, live, p["pos"], b["week"]), p["name"])
        return b, ctx, {p["id"]: p for p in b["players"]}

    # ---- (1) BM-3: a QB on his bye --------------------------------------------------------------
    def test_qb_on_bye_keeps_his_later_weeks(self):
        values = lambda pid, pos, wk: self.value(18.0 if wk == 14 else 20.0) if pos == "QB" else None  # noqa: E731
        b, ctx, by = self.build(values, week=14)
        qb = by["11"]
        self.assertTrue(qb["bye"])
        w = fixtures.if_plays_ros(qb["ros"])["weekly"]
        self.assertIsNone(w[14])                                    # the bye week itself stays empty
        self.assertEqual(w[15], 20.0)                               # our model on next week's game
        self.assertEqual(w[16], 22.0)                               # 20 x component 22 / 20
        self.assertEqual(w[17], 18.0)
        self.assertEqual(qb["ros"]["byes"], [14])
        self.assertGreater(qb["ros"]["value"], 0)
        # The same function as any other QB: model.qb_ros, anchored on next week's value.
        with mock.patch("qb_proj.projector_for", return_value=self.Proj()):
            direct = model.qb_ros(ctx, ctx.inp.matrix, 2026, 14, {"id": "11", "team": "AAA"}, None,
                                  ctx.next_values["11"])
        self.assertEqual(direct, fixtures.if_plays_ros(qb["ros"]))     # if he plays; the card's weeks are delivered

    def test_qb_without_any_value_gets_none_not_zero(self):
        b, ctx, by = self.build(lambda pid, pos, wk: None if pos == "QB" else self.value(9.0), week=14)
        self.assertIsNone(by["11"]["ros"])

    def test_qb_before_his_bye_scales_from_this_week(self):
        # Next week is the bye: no anchor, so later weeks scale from this week's level (as before).
        b, ctx, by = self.build(lambda pid, pos, wk: self.value(18.0) if pos == "QB" else None, week=13)
        self.assertEqual(fixtures.if_plays_ros(by["11"]["ros"])["weekly"], {13: 18.0, 14: None, 15: 20.0, 16: 22.0, 17: 18.0})

    # ---- (2) a K/DEF on its bye ------------------------------------------------------------------
    def test_kdef_on_bye_goes_through_the_one_kdef_method(self):
        def values(pid, pos, wk):   # the matrix agrees with our K/DEF model this week (k = 1); next week differs
            return self.value(9.9 if wk == 15 else 8.0) if pos in ("K", "DEF") else None
        _, _, before = self.build(values, week=13)
        b, ctx, bye = self.build(values, week=14)
        km, dm = model.shared(ctx, "kdef", lambda: None)
        for pid, raw in (("10", km.ros("10", ctx.inp.sleeper_players["10"], "AAA", 14)),
                         ("AAA", dm.ros("AAA", 14))):
            p, w = bye[pid], fixtures.if_plays_ros(bye[pid]["ros"])["weekly"]
            self.assertTrue(p["bye"])
            self.assertEqual(fixtures.if_plays_ros(p["ros"]), waivers.kdef_ros_live(ctx, pid, raw["weekly"], 14))
            self.assertIsNone(w[14])
            self.assertEqual(w[15], 9.9)                            # next week: our model on that game
            self.assertTrue(p["ros"]["next_direct"])
            self.assertNotEqual(raw["weekly"][15], 9.9)             # the raw K/DEF model's week no longer stands
            for later in (16, 17):                                  # the same weeks as a week earlier
                self.assertEqual(w[later], fixtures.if_plays_ros(before[pid]["ros"])["weekly"][later], (pid, later))

    # ---- (3) games under way or over -------------------------------------------------------------
    def test_locked_team_keeps_the_pre_kickoff_value_this_week(self):
        late = datetime(2026, 10, 12, 4, 0, tzinfo=timezone.utc)    # BBB @ AAA played Sunday
        wk = fixtures.WEEK

        def values(pid, pos, w):   # today's statuses: hurt in the game, ruled out
            if pos == "QB":
                return self.value(2.0 if w == wk else 21.0)
            return self.value(1.0 if w == wk else 11.0, neutral=3.0) if pos in ("RB", "WR", "TE") else None
        pre = {"3": self.value(9.0, neutral=8.0), "11": self.value(19.0)}
        b, ctx, by = self.build(values, now=late, pregame=pre)
        self.assertEqual(ctx.locked_teams, {"AAA", "BBB"})
        w3 = fixtures.if_plays_ros(by["3"]["ros"])["weekly"]
        self.assertEqual(w3[wk], 9.0)                               # before kickoff, not the 1.0 known now
        self.assertEqual(w3[wk + 1], 11.0)                          # later weeks: what we know now
        self.assertEqual(w3[wk + 2], 7.0)                           # (next 11 + today's neutral 3) / 2
        wq = fixtures.if_plays_ros(by["11"]["ros"])["weekly"]
        self.assertEqual(wq[wk], 19.0)
        self.assertEqual(wq[wk + 1], 21.0)
        # A free agent on a locked team goes the same way (waivers and trades call the same function).
        ctx.pregame_values["20"] = self.value(6.5)
        self.assertEqual(ctx.ros_live("20")["weekly"][wk], 6.5)
        # Not locked (CCC plays Monday): today's value.
        self.assertEqual(fixtures.if_plays_ros(by["7"]["ros"])["weekly"][wk], 1.0)
        # Breaking the rule: without the lock, this week's entry would be the post-kickoff number.
        ctx.locked_teams = set()
        self.assertEqual(ctx.ros_live("3")["weekly"][wk], 1.0)

    # ---- (4) BM-5 / INF-7: fast builds -----------------------------------------------------------
    def test_fast_build_reuses_the_full_builds_next_week(self):
        wk = fixtures.WEEK

        def values(pid, pos, w):   # base far under the volume model's week, as Sampson's was: k clips at 1.5
            v = {"RB": 12.0, "WR": 9.0, "TE": 7.0, "QB": 18.0}.get(pos, 8.0) + (1.3 if w > wk else 0.0)
            return self.value(v, base=2.0, neutral=v - 1.0)
        with tempfile.TemporaryDirectory() as d:
            full, cfull, by_full = self.build(values, cache_dir=Path(d), with_waivers=True)
            copy = Path(d) / f"next_values_2026_{wk:02d}.json"
            self.assertTrue(copy.exists())
            calls = []
            fast, cfast, by_fast = self.build(values, cache_dir=Path(d), fast=True, calls=calls, with_waivers=True)
            self.assertNotIn(wk + 1, calls)                         # the fast build never runs next week
            self.assertEqual(cfast.next_values, cfull.next_values)
            self.assertTrue(cfull.next_values)
            for pid, p in by_full.items():
                self.assertEqual(by_fast[pid]["ros"], p["ros"], p["name"])
            self.assertEqual([(t["player_id"], t["ros"]) for t in fast["waivers"]["targets"]],
                             [(t["player_id"], t["ros"]) for t in full["waivers"]["targets"]])
            self.assertFalse([x for x in fast["warnings"] if "Fast build" in x])
            # No copy to reuse: said on the page, and next week is the tested stand-in
            # (this week's level and the neutral game), never the volume model's week x k.
            copy.unlink()
            bare, cbare, by_bare = self.build(values, cache_dir=Path(d), fast=True)
            self.assertEqual(cbare.next_values, {})
            self.assertTrue([x for x in bare["warnings"] if x.startswith("Fast build")], bare["warnings"])
            for pid in ("1", "3", "5", "7"):
                r = fixtures.if_plays_ros(by_bare[pid]["ros"])
                level = r["weekly"][wk]
                self.assertEqual(r["k"], 1.5)
                self.assertEqual(r["weekly"][wk + 1], level - 0.5, by_bare[pid]["name"])   # (level + neutral) / 2
                self.assertNotEqual(r["weekly"][wk + 1],
                                    cbare.skill_ros(cbare.profile(pid, cbare.inp.sleeper_players[pid]), wk, 1.5)["weekly"][wk + 1])
                self.assertFalse(r["next_direct"])

    def test_full_build_that_fails_next_week_reads_the_copy(self):
        wk = fixtures.WEEK
        ok = lambda pid, pos, w: self.value(10.0 + (w - wk))  # noqa: E731

        def broken(pid, pos, w):
            if w > wk:
                raise RuntimeError("no lines")
            return ok(pid, pos, w)
        with tempfile.TemporaryDirectory() as d:
            _, cfull, _ = self.build(ok, cache_dir=Path(d))
            b, ctx, _ = self.build(broken, cache_dir=Path(d))
            self.assertEqual(ctx.next_values, cfull.next_values)
            self.assertTrue([x for x in b["warnings"] if "Next week's projections failed" in x and "full build of" in x],
                            b["warnings"])

    def test_replay_never_reads_or_keeps_a_copy(self):
        # A replay's statuses are that week's report: it always runs next week itself.
        with tempfile.TemporaryDirectory() as d:
            inp = fixtures.inputs(with_waivers=False)
            inp.injury_source = "nflverse"
            inp.matrix = SimpleNamespace(id_map={}, f=SimpleNamespace(cache_dir=Path(d)))
            calls = []
            with mock.patch.dict(os.environ, {"FAST_BUILD": "1"}), \
                    mock.patch("matrix.live", side_effect=self.fake_live(inp, lambda *a: self.value(9.0), calls)):
                vals, notes = model.next_week_values(inp, inp.week, inp.now)
            self.assertEqual(calls, [inp.week + 1])
            self.assertTrue(vals)
            self.assertEqual((notes, list(Path(d).iterdir())), ([], []))

    # ---- (5) BM-4: a QB without a value never outranks one with a value ---------------------------
    @staticmethod
    def qb(pid, exp, valued):
        return {"id": pid, "pos": "QB", "exp_pts": exp, "matrix": {"factors": []} if valued else None,
                "bye": False, "on_ir": False, "injury": {"status": None}}

    def test_qb_without_a_value_ranks_under_one_with_a_value(self):
        a, blind = self.qb("a", 21.4, True), self.qb("blind", None, False)
        for current in (set(), {"a"}, {"blind"}, {"a", "blind"}):
            self.assertLess(model._score(blind, current), model._score(a, current), current)
        self.assertEqual(model._fill([blind, a], ["QB"], current={"a"}), [("QB", "a")])        # the review's case
        self.assertEqual(model._fill([blind, a], ["QB"], current=set()), [("QB", "a")])
        self.assertEqual(model._fill([blind, a], ["QB", "SUPER_FLEX"], current={"a", "blind"}),
                         [("QB", "a"), ("SUPER_FLEX", "blind")])
        wr = {"id": "wr", "pos": "WR", "exp_pts": 3.0, "bye": False, "on_ir": False, "injury": {"status": None}}
        self.assertEqual(model._fill([blind, a, wr], ["QB", "SUPER_FLEX"], current={"a"}),
                         [("QB", "a"), ("SUPER_FLEX", "wr")])       # under every player we do value

    def test_keep_sleepers_starter_only_without_a_valued_starter(self):
        a, b_ = self.qb("a", None, False), self.qb("b", None, False)
        # Our model values no QB: Sleeper's starter stays (the old rule).
        self.assertEqual(model._fill([b_, a], ["QB"], current={"a"}), [("QB", "a")])
        # Sleeper's own starter has no value and the one we value sits on the bench: he isn't
        # benched for being unmatched (the card says "check him by hand").
        v = self.qb("v", 18.0, True)
        self.assertEqual(model._fill([v, a], ["QB"], current={"a"}), [("QB", "a")])
        self.assertEqual(model._keep_qbs([v, a], {"a"}), {"a"})
        self.assertEqual(model._keep_qbs([v, a], {"v"}), set())
        self.assertEqual(model._keep_qbs([v, a], set()), set())

    def test_qb_without_a_value_is_flagged(self):
        def qb_games(inp):   # the fixture QB has no stat rows: give him games, so he's matched and active
            for w in range(1, fixtures.WEEK):
                inp.player_weeks.append(fixtures._stat_row(2026, w, "11", "AAA", 0, 3, 0))
                inp.snaps.append({"game_type": "REG", "week": str(w), "player": "Signal Kilo", "team": "AAA",
                                  "position": "QB", "offense_pct": "1.0"})
        codes = lambda by: [f["code"] for f in by["11"]["flags"]]  # noqa: E731
        _, _, by = self.build(lambda pid, pos, wk: self.value(9.0) if pos != "QB" else None, prep=qb_games)
        self.assertIn("no_projection", codes(by))
        _, _, by = self.build(lambda pid, pos, wk: self.value(9.0), prep=qb_games)              # valued: no flag
        self.assertNotIn("no_projection", codes(by))
        _, _, by = self.build(lambda pid, pos, wk: self.value(9.0) if pos != "QB" else None)  # "unmatched" says it already
        self.assertEqual(codes(by).count("unmatched"), 1)
        self.assertNotIn("no_projection", codes(by))

    # ---- (6) one public function for every position and roster -----------------------------------
    def test_ros_live_covers_every_position_rostered_or_free(self):
        wk = fixtures.WEEK
        values = lambda pid, pos, w: self.value({"QB": 18.0, "K": 8.0, "DEF": 7.0}.get(pos, 10.0) + (w - wk), neutral=9.0)  # noqa: E731
        b, ctx, by = self.build(values)
        sps = ctx.inp.sleeper_players
        km, dm = model.shared(ctx, "kdef", lambda: None)
        with mock.patch("qb_proj.projector_for", return_value=self.Proj()):
            # RB/WR/TE: skill_ros_live, a free agent ("20") as a rostered player ("3").
            for pid in ("3", "20", "21"):
                self.assertEqual(ctx.ros_live(pid), ctx.skill_ros_live(ctx.profile(pid, sps[pid]), pid, wk))
            # K/DEF: waivers.kdef_ros_live on our K/DEF model's weeks, mine and free ("22", "BBB").
            for pid, team in (("10", "AAA"), ("22", "BBB")):
                self.assertEqual(ctx.ros_live(pid), waivers.kdef_ros_live(ctx, pid, km.ros(pid, sps[pid], team, wk)["weekly"], wk))
            for team in ("AAA", "BBB"):
                self.assertEqual(ctx.ros_live(team), waivers.kdef_ros_live(ctx, team, dm.ros(team, wk)["weekly"], wk))
            self.assertEqual(ctx.ros_live("BBB", {}), ctx.ros_live("BBB"))          # a team code alone is enough
            # QB: qb_ros, from the id and record alone.
            q = ctx.ros_live("11", sps["11"], wk)
            self.assertEqual(q, model.qb_ros(ctx, ctx.inp.matrix, 2026, wk, {"id": "11", "team": "AAA"},
                                             ctx.matrix_values["11"], ctx.next_values["11"]))
            self.assertEqual((q["weekly"][wk], q["weekly"][wk + 1]), (18.0, 19.0))
            # A later first week, and nothing for a player we know nothing about.
            self.assertEqual(sorted(ctx.ros_live("3", wk=wk + 2)["weekly"]), list(range(wk + 2, 18)))
            self.assertIsNone(ctx.ros_live("999", {"position": "WR"}))
            self.assertIsNone(ctx.ros_live("998", {"position": "LB", "team": "AAA"}))


def inp_games(inp) -> set:
    """{(team, week)} with a game this season in the fixture schedule."""
    out = set()
    for g in inp.schedule:
        if int(g["season"]) == inp.season:
            out.update({(g["home_team"], int(g["week"])), (g["away_team"], int(g["week"]))})
    return out


from datetime import timedelta  # noqa: E402


class AbsentStarterQB(unittest.TestCase):
    """model.qb_ros for his team's starter who is ruled out or doubtful now (code review 30 Nov 2026,
    Phase 2 follow-up). The matrix gives anyone but the expected starter his backup share (about 1
    point), this week and, with the status carried into next week's run, next week too, so a starter
    out for one game read about 1 point a week to Week 17. His later weeks stand on his healthy
    starter level (the component model's projection of him as the starter); the callers discount
    his availability (waivers.absent_share). A backup who is out stays a backup; a healthy starter
    doesn't change. AAA's QB is "11"; AAA's bye is Week 14."""

    S, B, T = fixtures.GSIS["11"], "00-00B", "00-00T"
    Proj = OneRestOfSeasonPath.Proj                 # component points: 13: 18, 15: 20, 16: 22, 17: 18, else 19
    value = staticmethod(OneRestOfSeasonPath.value)

    @classmethod
    def backup(cls, v, status="Out"):
        """Our model's row for a QB who isn't the expected starter: his backup share."""
        return {**cls.value(v), "p_play": 0.0, "value": 0.0, "status": status,
                "factors": [{"factor": "qb_backup", "label": "Not the expected starter: backup share",
                             "value": v, "points": round(v - 17.0, 2)}]}

    # ---- the synthetic QB context (qb_context.QBContext) ----------------------------------------
    @staticmethod
    def kickoff(w):
        return datetime(2026, 9, 13, 17, 0, tzinfo=timezone.utc) + timedelta(days=7 * (w - 1))

    def context(self, charts, starters, out=(), snaps=None):
        """charts: {first week: depth order} (a dated snapshot two days before that week's kickoff);
        starters: {week: gsis} for played games; out: [(week, gsis, status)]; snaps: {week: {gsis:
        dropbacks}} to override who took the snaps in a game."""
        import qb_context
        when = lambda w: (self.kickoff(w) - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
        depth = [(when(w), "AAA", g, g, rank) for w, order in charts.items() for rank, g in enumerate(order, 1)]
        games = {(2026, w, "AAA"): {g: {"name": g, "db": db, "epa": 0.0, "pts": 0.0}
                                    for g, db in ((snaps or {}).get(w) or {s: 35.0}).items()}
                 for w, s in starters.items()}
        inj = [{"week": w, "team": "AAA", "gsis_id": g, "report_status": st} for w, g, st in out]
        return qb_context.QBContext(games, {2026: depth}, {2026: inj}, {(2026, w, "AAA"): self.kickoff(w) for w in range(1, 18)})

    def is_out_starter(self, qc, g, wk=13):
        with mock.patch("qb_context.context_for", return_value=qc):
            return model.qb_out_starter(object(), 2026, wk, g, "AAA")

    def test_out_starter_still_first_on_the_chart(self):
        S, B = self.S, self.B
        for status in ("Out", "Doubtful", "IR"):
            qc = self.context({1: [S, B]}, {w: S for w in range(7, 13)}, out=[(13, S, status)])
            self.assertEqual(qc.expected_starter("AAA", 2026, 13)[0], B)       # the row he gets is a backup's
            self.assertTrue(self.is_out_starter(qc, S), status)
            self.assertFalse(self.is_out_starter(qc, B), status)              # the fill-in is healthy
            self.assertEqual(qc.status[(2026, 13, S)], status)                # his status is left as it was
            self.assertEqual(qc.expected_starter("AAA", 2026, 13)[0], B)

    def test_first_on_the_chart_this_week_then_ruled_out(self):
        # Promoted over the man who had started every game, then ruled out before his first start:
        # only the chart says the job is his (his own status left out, he is the expected starter).
        S, B = self.S, self.B
        qc = self.context({1: [B, S], 13: [S, B]}, {w: B for w in range(7, 13)}, out=[(13, S, "Out")])
        self.assertEqual(qc.expected_starter("AAA", 2026, 12)[0], B)
        self.assertTrue(self.is_out_starter(qc, S))

    def test_healthy_or_questionable_starter_is_not_one(self):
        S, B = self.S, self.B
        self.assertFalse(self.is_out_starter(self.context({1: [S, B]}, {w: S for w in range(7, 13)}), S))
        qc = self.context({1: [S, B]}, {w: S for w in range(7, 13)}, out=[(13, S, "Questionable")])
        self.assertFalse(self.is_out_starter(qc, S))

    def test_a_backup_who_is_out_stays_a_backup(self):
        S, B, T = self.S, self.B, self.T
        qc = self.context({1: [S, B, T]}, {w: S for w in range(7, 13)}, out=[(13, B, "Out"), (13, T, "IR")])
        self.assertFalse(self.is_out_starter(qc, B))
        self.assertFalse(self.is_out_starter(qc, T))

    def test_starter_and_backup_both_out_only_the_starter_is_one(self):
        # With his own status left out the backup is this week's expected starter, but only because
        # the man ahead of him is ruled out too: he is not his team's starter when healthy.
        S, B, T = self.S, self.B, self.T
        qc = self.context({1: [S, B, T]}, {w: S for w in range(7, 13)}, out=[(13, S, "Out"), (13, B, "Out")])
        self.assertEqual(qc.expected_starter("AAA", 2026, 13), (T, "injury report"))
        self.assertTrue(self.is_out_starter(qc, S))
        self.assertFalse(self.is_out_starter(qc, B))
        self.assertFalse(self.is_out_starter(qc, T))                          # the third man is healthy
        # No depth chart at all (the last game's starter, then most dropbacks there): the same.
        qc = self.context({}, {w: S for w in range(7, 13)}, out=[(13, S, "Out"), (13, B, "Out")],
                          snaps={12: {S: 30.0, B: 5.0}})
        self.assertTrue(self.is_out_starter(qc, S))
        self.assertFalse(self.is_out_starter(qc, B))

    def test_chart_dropped_the_injured_starter_down_the_order(self):
        # Out in Week 12 (the backup started) and again now; the chart lists the fill-in first since.
        S, B, T = self.S, self.B, self.T
        qc = self.context({1: [S, B, T], 12: [B, T, S]}, {**{w: S for w in range(7, 12)}, 12: B},
                          out=[(12, S, "Out"), (13, S, "Out")])
        self.assertEqual(qc.depth_order("AAA", 2026, 13)[0], [B, T, S])
        self.assertTrue(self.is_out_starter(qc, S))
        # Hurt during his last game: the man who replaced him took more of the snaps that day.
        qc = self.context({1: [S, B, T], 12: [B, T, S]}, {**{w: S for w in range(7, 11)}, 11: B, 12: B},
                          out=[(12, S, "Out"), (13, S, "Out")], snaps={11: {S: 6.0, B: 30.0}})
        self.assertEqual(qc.game_starter(2026, 11, "AAA"), B)
        self.assertTrue(self.is_out_starter(qc, S))

    def test_a_fill_in_who_is_out_once_the_starter_is_back_is_not_one(self):
        # B started Week 12 only because S was ruled out (source: the injury report); now B is out.
        S, B = self.S, self.B
        qc = self.context({1: [S, B]}, {**{w: S for w in range(7, 12)}, 12: B}, out=[(12, S, "Out"), (13, B, "Out")])
        self.assertEqual(qc.expected_starter("AAA", 2026, 12), (B, "injury report"))
        self.assertEqual(qc.expected_starter("AAA", 2026, 13)[0], S)
        self.assertFalse(self.is_out_starter(qc, B))

    def test_a_benched_quarterback_who_is_out_is_not_one(self):
        # Benched two games ago (no injury listing while he sat): the job is the other man's.
        S, B = self.S, self.B
        qc = self.context({1: [S, B], 11: [B, S]}, {**{w: S for w in range(7, 11)}, 11: B, 12: B}, out=[(13, S, "Out")])
        self.assertFalse(self.is_out_starter(qc, S))

    def test_no_qb_context_means_no_change(self):
        self.assertFalse(model.qb_out_starter(SimpleNamespace(), 2026, 13, self.S, "AAA"))

    def test_backup_row_is_told_by_the_row(self):
        self.assertTrue(model._qb_backup_row(self.backup(1.5)))
        self.assertTrue(model._qb_backup_row(self.backup(1.5, status=None)))   # the factor alone says so
        self.assertTrue(model._qb_backup_row({**self.value(1.5), "status": "Out"}))
        self.assertTrue(model._qb_backup_row({**self.value(1.5), "status": "IR (off report)"}))
        self.assertFalse(model._qb_backup_row(self.value(18.0)))
        self.assertFalse(model._qb_backup_row({**self.value(18.0), "status": "Questionable"}))
        self.assertFalse(model._qb_backup_row(None))

    # ---- qb_ros ---------------------------------------------------------------------------------
    def ros(self, wk, m, nxt, qc=None, out_starter=None, this=None):
        ctx = Ctx(fixtures.inputs(week=wk, with_waivers=False))
        U = SimpleNamespace(id_map=dict(fixtures.GSIS))
        how = (mock.patch("model.qb_out_starter", return_value=out_starter) if out_starter is not None
               else mock.patch("qb_context.context_for", return_value=qc))
        with how, mock.patch("qb_proj.projector_for", return_value=self.Proj()):
            return model.qb_ros(ctx, U, 2026, wk, {"id": "11", "team": "AAA"}, m, nxt, this=this)

    def out_context(self, g, charts=None):
        S, B = self.S, self.B
        return self.context(charts or {1: [S, B]}, {w: S for w in range(6, 12)},
                            out=[(12, g, "Out"), (13, g, "Out")])

    def test_out_starter_keeps_a_starters_level_in_later_weeks(self):
        # Week 12: this week's row and next week's are both a backup's (his status is carried).
        r = self.ros(12, self.backup(1.5), self.backup(1.4), qc=self.out_context(self.S))
        self.assertEqual(r["weekly"], {12: 1.5, 13: 18.0, 14: None, 15: 20.0, 16: 22.0, 17: 18.0})
        self.assertTrue(r["healthy_anchor"])
        self.assertGreater(r["value"], 12.0)                                  # was about 1.5
        # Week 13, the bye next: no next-week row at all, and this week's backup row is not the level.
        r = self.ros(13, self.backup(1.5), None, out_starter=True)
        self.assertEqual(r["weekly"], {13: 1.5, 14: None, 15: 20.0, 16: 22.0, 17: 18.0})
        # On his bye (no row this week), next week's row a backup's.
        r = self.ros(14, None, self.backup(1.4), out_starter=True)
        self.assertEqual(r["weekly"], {14: None, 15: 20.0, 16: 22.0, 17: 18.0})
        # Before the availability rule: the same weeks as the healthy starter's component level.
        self.assertEqual({w: v for w, v in r["weekly"].items() if w > 14},
                         {w: v for w, v in r["component"].items() if w > 14})

    def test_no_week_after_the_fantasy_season(self):
        # Week 18: nothing left to value, as for every other position (it gave {18: this week's mean}).
        r = self.ros(18, self.value(23.6), None, out_starter=False)
        self.assertEqual((r["weekly"], r["value"], r["byes"]), ({}, 0.0, []))
        # ...and Week 17 is still this week's mean.
        self.assertEqual(self.ros(17, self.value(23.6), None, out_starter=False)["weekly"], {17: 23.6})

    def test_the_anchor_is_his_teams_next_game_not_this_one(self):
        # This week's game is far easier on paper than the rest: later weeks stand on next week's
        # component projection, not on this week's moved by the clipped week-to-week ratio.
        class Soft(self.Proj):
            COMP = {12: 30.0, 13: 18.0, 15: 20.0, 16: 22.0, 17: 18.0}
        with mock.patch.object(AbsentStarterQB, "Proj", Soft):
            r = self.ros(12, self.backup(1.5), self.backup(1.4), out_starter=True)
        self.assertEqual(r["weekly"], {12: 1.5, 13: 18.0, 14: None, 15: 20.0, 16: 22.0, 17: 18.0})

    def test_next_weeks_row_as_the_starter_stays_the_anchor(self):
        # A replay: the report rules him out this week only, and next week's run has him starting.
        r = self.ros(12, self.backup(1.5), self.value(21.0), out_starter=True)
        self.assertEqual(r["weekly"], {12: 1.5, 13: 21.0, 14: None, 15: 23.3, 16: 25.7, 17: 21.0})
        self.assertNotIn("healthy_anchor", r)

    def test_a_backup_who_is_out_does_not_change(self):
        # The same rows for the man behind the starter: the real rule on the synthetic context.
        charts = {1: [self.B, self.S]}                                        # "11" is second on the chart
        qc = self.context(charts, {w: self.B for w in range(6, 12)}, out=[(12, self.S, "Out"), (13, self.S, "Out")])
        r = self.ros(12, self.backup(1.5), self.backup(1.4), qc=qc)
        self.assertEqual(r["weekly"], {12: 1.5, 13: 1.4, 14: None, 15: 1.6, 16: 1.7, 17: 1.4})
        self.assertNotIn("healthy_anchor", r)
        self.assertEqual(r, self.ros(12, self.backup(1.5), self.backup(1.4), out_starter=False))
        r = self.ros(13, self.backup(1.5), None, qc=qc)
        self.assertEqual(r["weekly"], {13: 1.5, 14: None, 15: 1.7, 16: 1.8, 17: 1.5})

    def test_a_healthy_starter_does_not_change(self):
        qc = self.context({1: [self.S, self.B]}, {w: self.S for w in range(6, 12)})
        r = self.ros(12, self.value(17.0), self.value(21.0), qc=qc)
        self.assertEqual(r["weekly"], {12: 17.0, 13: 21.0, 14: None, 15: 23.3, 16: 25.7, 17: 21.0})
        r = self.ros(13, self.value(18.0), None, qc=qc)
        self.assertEqual(r["weekly"], {13: 18.0, 14: None, 15: 20.0, 16: 22.0, 17: 18.0})
        for x in (r, self.ros(12, self.value(17.0), self.value(21.0), qc=qc)):
            self.assertNotIn("healthy_anchor", x)
        # ...and the rule is never the reason: the same with it forced off, or with no QB context.
        self.assertEqual(r, self.ros(13, self.value(18.0), None, out_starter=False))
        self.assertEqual(r, self.ros(13, self.value(18.0), None, qc=None))

    def test_a_game_under_way_keeps_the_pre_kickoff_value_this_week(self):
        r = self.ros(12, self.backup(1.5), self.backup(1.4), out_starter=True, this=self.value(19.0))
        self.assertEqual(r["weekly"][12], 19.0)                               # hurt in the game: what we showed
        self.assertEqual(r["weekly"][13], 18.0)

    # ---- the callers price his availability ------------------------------------------------------
    def test_trades_discount_the_starters_level_by_status(self):
        import trades
        inp = fixtures.inputs(week=12, with_waivers=False)
        inp.matrix = SimpleNamespace(id_map=dict(fixtures.GSIS))
        ctx = Ctx(inp)
        ctx.matrix_values, ctx.next_values = {"11": self.backup(1.5)}, {"11": self.backup(1.4)}
        ctx.pregame_values, ctx.locked_teams = {}, set()
        sp = dict(inp.sleeper_players["11"])

        def weeks(status, out_starter=True):
            with mock.patch("model.qb_out_starter", return_value=out_starter), \
                    mock.patch("qb_proj.projector_for", return_value=self.Proj()):
                return trades.ros_weekly(ctx, inp, "11", {**sp, "injury_status": status})
        # The no-timeline rule by status (waivers.absent_share): when Out or Doubtful, the measured
        # chance he is back by his team's j-th game after this week (Dec 2026; before, half), and
        # nothing on a reserve list, as before. Weeks 13, 15, 16 and 17 are games 1-4 (Week 14 is
        # the bye); his starter's weeks are 18, 20, 22 and 18.
        curves = {"Out": [0.0, 0.25, 0.5, 0.75, 0.875], "Doubtful": [0.0, 0.5, 0.75, 0.875, 0.875],
                  "IR": waivers.status_curves()["IR"]}                         # the served one: 0
        patch = mock.patch.object(waivers, "status_curves", lambda: curves)
        patch.start()
        self.addCleanup(patch.stop)
        self.assertEqual(weeks("Out"), {12: 0.0, 13: 4.5, 14: None, 15: 10.0, 16: 16.5, 17: 15.75})
        self.assertEqual(weeks("Doubtful"), {12: 0.0, 13: 9.0, 14: None, 15: 15.0, 16: 19.25, 17: 15.75})
        self.assertEqual(weeks("IR"), {12: 0.0, 13: 0.0, 14: None, 15: 0.0, 16: 0.0, 17: 0.0})      # a reserve list: 0
        # The backup's weeks before the fix, for the same Out starter: under a point a week.
        self.assertEqual(weeks("Out", out_starter=False)[13], 0.35)           # 1.4 x 25%
        # Bids go the same way, from the card.
        with mock.patch("model.qb_out_starter", return_value=True), \
                mock.patch("qb_proj.projector_for", return_value=self.Proj()):
            card = {"id": "11", "pos": "QB", "team": "AAA", "exp_pts": 0.0, "mean_pts": 1.5, "bye": False,
                    "on_ir": False, "injury": {"status": "Out"}, "ros": ctx.ros_live("11")}
        self.assertEqual(waivers.lineup_entry(card, 12, {"AAA": {14}})["weekly"],
                         {12: 0.0, 13: 4.5, 14: None, 15: 10.0, 16: 16.5, 17: 15.75})

    def test_through_the_board(self):
        """build_board on the synthetic league: my QB is ruled out this week (both of his rows are a
        backup's), and his card's later weeks are a starter's."""
        def values(pid, pos, wk):
            if pid == "11":
                return self.backup(1.5 if wk == 12 else 1.4)
            return OneRestOfSeasonPath.value(8.0) if pos != "QB" else None

        def prep(inp):
            inp.sleeper_players["11"].update(injury_status="Out", injury_body_part="Shoulder")
        helper = OneRestOfSeasonPath("test_ros_live_covers_every_position_rostered_or_free")
        seen = []

        def rule(U, season, wk, gsis, team):
            seen.append((season, wk, gsis, team))
            return gsis == self.S
        with mock.patch("model.qb_out_starter", side_effect=rule):
            b, ctx, by = helper.build(values, week=12, prep=prep)
        self.assertIn((2026, 12, self.S, "AAA"), seen)
        qb = by["11"]
        self.assertEqual(qb["injury"]["status"], "Out")
        # Since Dec 2026 the card is priced for his absence once (waivers.priced_ros, the rule trades
        # use): a starter's level x the chance an Out player is back by each game (Week 14: bye).
        def priced(raw):
            j, out = 0, {}
            for w, v in raw.items():
                j += w > 12 and v is not None
                out[w] = v if w == 12 or v is None else round(v * waivers.absent_share("Out", j), 2)
            return out
        starter = {12: 1.5, 13: 18.0, 14: None, 15: 20.0, 16: 22.0, 17: 18.0}
        self.assertEqual({w: v for w, v in qb["ros"]["weekly"].items() if w > 12},
                         {w: v for w, v in priced(starter).items() if w > 12})
        self.assertEqual(qb["ros"]["before_returns"], ctx.ros(starter)["value"])
        self.assertTrue(qb["ros"]["healthy_anchor"])
        # Breaking the rule: a backup's weeks to Week 17.
        with mock.patch("model.qb_out_starter", return_value=False):
            _, _, old = helper.build(values, week=12, prep=prep)
        backup = {12: 1.5, 13: 1.4, 14: None, 15: 1.6, 16: 1.7, 17: 1.4}
        self.assertEqual({w: v for w, v in old["11"]["ros"]["weekly"].items() if w > 12},
                         {w: v for w, v in priced(backup).items() if w > 12})
