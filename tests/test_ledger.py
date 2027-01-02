"""Offline tests for the prediction ledger (scripts/ledger.py)."""
import json
import math
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import ledger  # noqa: E402


def board(exp_a, exp_b, generated="2026-11-26T10:00:00Z"):
    return {"season": 2026, "week": 12, "generated_at": generated, "first_lock_utc": "2026-11-27T01:00:00Z",
            "players": [
                {"id": "a", "name": "Early", "pos": "WR", "kickoff_utc": "2026-11-27T01:00:00Z", "exp_pts": exp_a},
                {"id": "b", "name": "Late", "pos": "RB", "kickoff_utc": "2026-11-30T18:00:00Z", "exp_pts": exp_b}],
            "lineup": [{"slot": "WR", "player_id": "a"}], "late_swap": [], "waivers": None}


def at(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


class Ledger(unittest.TestCase):
    def test_frozen_factor_table_has_no_rank_value(self):
        """The ledger's frozen "Why" table keeps each rank input's points, never its value or rank label."""
        import own_model as OM
        b = board(10.0, 12.0)
        b["players"][1]["matrix"] = {"intercept": 5.0, "factors": [
            {"factor": "ecr_wk_inv", "label": "Expert rank this week (1/rank)", "value": 0.0833, "points": 1.4},
            {"factor": "om_rb_esh", "label": "Experts' share of the backfield", "value": 0.61, "points": 0.3},
            {"factor": "implied", "label": "Team implied points", "value": 24.5, "points": 0.8}]}
        with tempfile.TemporaryDirectory() as d:
            rec = ledger.update(b, Path(d), now=at("2026-11-26T10:00:00Z"))
            text = (Path(d) / "2026" / "week_12.json").read_text()
        f = rec["players"]["b"]["matrix"]["factors"]
        self.assertEqual([c.get("value") for c in f], [None, None, 24.5])
        self.assertEqual([c["points"] for c in f], [1.4, 0.3, 0.8])
        self.assertEqual({c["label"] for c in f[:2]}, {OM.RANK_LABEL})
        for bad in ("0.0833", "0.61", "Expert rank"):
            self.assertNotIn(bad, text)

    def test_updates_until_kickoff_then_freezes(self):
        with tempfile.TemporaryDirectory() as d:
            ledger.update(board(10.0, 12.0), Path(d), now=at("2026-11-26T10:00:00Z"))
            ledger.update(board(11.0, 12.5, "2026-11-26T20:00:00Z"), Path(d), now=at("2026-11-26T20:00:00Z"))
            # Early's game has started: a later build must not rewrite what we published.
            rec = ledger.update(board(99.0, 13.0, "2026-11-28T10:00:00Z"), Path(d), now=at("2026-11-28T10:00:00Z"))
            self.assertEqual(rec["players"]["a"]["exp_pts"], 11.0)
            self.assertTrue(rec["players"]["a"]["frozen"])
            self.assertEqual(rec["players"]["b"]["exp_pts"], 13.0)
            self.assertFalse(rec["players"]["b"]["frozen"])
            self.assertEqual(ledger.published(Path(d), 2026, 12), {"a": 11.0, "b": 13.0})

    def test_pregame_entries_are_those_published_before_kickoff(self):
        """What the board showed before a game: an entry first recorded by a build after its kickoff
        (frozen on sight, so post-kickoff numbers) isn't one."""
        with tempfile.TemporaryDirectory() as d:
            ledger.update(board(10.0, 12.0), Path(d), now=at("2026-11-26T10:00:00Z"))
            late = board(0.0, 13.0, "2026-11-28T10:00:00Z")
            late["players"].append({"id": "c", "name": "Joined", "pos": "TE", "kickoff_utc": "2026-11-27T01:00:00Z",
                                    "exp_pts": 0.0})
            ledger.update(late, Path(d), now=at("2026-11-28T10:00:00Z"))
            pre = ledger.pregame_entries(d, 2026, 12)
            self.assertEqual(sorted(pre), ["a", "b"])
            self.assertEqual(pre["a"]["exp_pts"], 10.0)
            self.assertIsNone(ledger.pregame({"published_at": "2026-11-28T10:00:00Z", "kickoff_utc": None}))
            self.assertEqual(ledger.pregame_entries(None, 2026, 12), {})

    def test_decisions_freeze_at_first_lock(self):
        with tempfile.TemporaryDirectory() as d:
            ledger.update(board(10.0, 12.0), Path(d), now=at("2026-11-26T10:00:00Z"))
            b2 = board(10.0, 12.0, "2026-11-28T10:00:00Z")
            b2["lineup"] = [{"slot": "WR", "player_id": "b"}]
            ledger.update(b2, Path(d), now=at("2026-11-28T10:00:00Z"))  # first lock passed: decisions froze
            rec = ledger.update(b2, Path(d), now=at("2026-11-29T10:00:00Z"))
            self.assertTrue(rec["decisions"]["frozen"])
            # The lineup published before the first lock stands; post-lock builds can't change it.
            self.assertEqual(rec["decisions"]["lineup"], [{"slot": "WR", "player_id": "a"}])

    def test_signals_record_each_adp_fetch(self):
        """The experts' keeper price (scripts/adp.py): each new fetch is recorded point in time in the signals file;
        a build that read the cache carries no "adp" key (build_board.write_signals)."""
        import build_board as BB
        a = {"season": 2027, "state": "ok", "fetched_at": "2027-02-15T04:10:00Z", "as_of": "2027-02-14",
             "sources": 4, "n_rows": 2, "rows": {"a": 56.37, "b": 97.81}}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "signals.json"
            BB.write_signals(p, {"season": 2026, "week": 17}, {"adp": a})
            sig = json.loads(p.read_text())
            self.assertEqual(sig["adp"], a)
            p.unlink()
            BB.write_signals(p, {"season": 2026, "week": 17}, {})
            self.assertFalse(p.exists())
            ledger.update_signals(sig, Path(d), now=at("2027-02-15T04:20:00Z"))
            ledger.update_signals(sig, Path(d), now=at("2027-02-15T16:20:00Z"))      # same fetch: kept once
            b = dict(a, fetched_at="2027-02-16T04:10:00Z")                           # same list next day
            ledger.update_signals(dict(sig, adp=b), Path(d), now=at("2027-02-16T04:20:00Z"))
            c = dict(a, fetched_at="2027-02-17T04:10:00Z", rows={"a": 50.1}, n_rows=1, as_of="2027-02-16")
            rec = ledger.update_signals(dict(sig, adp=c), Path(d), now=at("2027-02-17T04:20:00Z"))
            book = rec["adp"]
            self.assertEqual(len(book), 2)
            self.assertEqual(book[0]["first_seen"], "2027-02-15T04:20:00Z")
            self.assertEqual(book[0]["last_fetched_at"], "2027-02-16T04:10:00Z")
            self.assertEqual(book[0]["rows"], {"a": 56.37, "b": 97.81})
            self.assertEqual((book[1]["as_of"], book[1]["rows"]), ("2027-02-16", {"a": 50.1}))

    def test_signals_record_each_scrape_once_with_when_we_saw_it(self):
        sig = {"season": 2026, "week": 13, "experts_date": "2026-11-27", "experts_fetched_at": "2026-11-27T09:00:00Z",
               "ecr": {"a": {"pos": "WR", "wk": 3.5, "ros": 6.0}, "DAL": {"pos": "DEF", "wk": 2.0}},
               "trending": {"a": 120}, "trending_fetched_at": "2026-11-27T09:01:00Z"}
        with tempfile.TemporaryDirectory() as d:
            ledger.update_signals(sig, Path(d), now=at("2026-11-27T09:10:00Z"))
            later = dict(sig, ecr={"a": {"pos": "WR", "wk": 99.0, "ros": 99.0}}, trending={"a": 300},
                         trending_fetched_at="2026-11-28T09:01:00Z")
            rec = ledger.update_signals(later, Path(d), now=at("2026-11-28T09:10:00Z"))
            ledger.update_signals(later, Path(d), now=at("2026-11-28T12:10:00Z"))   # same fetch: no new snapshot
            rec = ledger.load_signals(Path(d), 2026, 13)
            s = rec["ecr"]["2026-11-27"]
            self.assertEqual(s["first_seen"], "2026-11-27T09:10:00Z")    # the first copy stands
            self.assertEqual(s["ranks"]["a"], ["WR", 3.5, 6.0])
            self.assertEqual([t["adds"]["a"] for t in rec["trending"]], [120, 300])
            self.assertEqual(rec["updates"], 3)
            # Usable only for games after the scrape's date and after we first saw it.
            self.assertEqual(ledger.ecr_before(rec, "2026-11-30T18:00:00Z")["a"], ["WR", 3.5, 6.0])
            self.assertEqual(ledger.ecr_before(rec, "2026-11-27T01:00:00Z"), {})   # Thanksgiving: too early

    def test_news_recorded_on_change_with_first_seen(self):
        F = ledger.NEWS_FIELDS
        q = ["Questionable", "Hamstring", None, None, None, None, "RB", 1, 1000, "KC"]
        sig = {"season": 2026, "week": 13, "news": {"r1": q}, "news_fetched_at": "2026-12-02T16:10:00Z"}
        with tempfile.TemporaryDirectory() as d:
            ledger.update_signals(sig, Path(d))
            ledger.update_signals(dict(sig, news_fetched_at="2026-12-02T19:10:00Z"), Path(d))   # unchanged
            cleared = [None, None, None, None, None, None, "RB", 1, 2000, "KC"]
            ledger.update_signals(dict(sig, news={"r1": cleared}, news_fetched_at="2026-12-05T16:10:00Z"), Path(d))
            rec = ledger.load_signals(Path(d), 2026, 13)
            self.assertEqual([e[0] for e in rec["news"]["r1"]], ["2026-12-02T16:10:00Z", "2026-12-05T16:10:00Z"])
            got = ledger.news_before(rec, "r1", "2026-12-04T01:15:00Z")    # Thursday night: still Questionable
            self.assertEqual(got["injury_status"], "Questionable")
            self.assertEqual(set(got), set(F))
            self.assertIsNone(ledger.news_before(rec, "r1", "2026-12-02T16:00:00Z"))   # before we saw anything
            self.assertIsNone(ledger.news_before(rec, "r1", "2026-12-07T18:00:00Z")["injury_status"])   # cleared

    def test_live_news_picks_skill_players_and_prefers_the_fresh_copy(self):
        import features
        players = {"a": {"position": "RB", "team": "KC", "depth_chart_order": 1, "injury_status": None,
                         "news_updated": 1},
                   "b": {"position": "OT", "team": "KC", "depth_chart_order": 1},      # not a fantasy position
                   "c": {"position": "WR", "team": None, "injury_status": "IR"},       # no team
                   "d": {"position": "WR", "team": "DAL"}}                             # no slot, no status, not projected
        fresh = {"a": {"injury_status": "Questionable", "news_updated": 5, "first_name": "x"}}
        got = features.live_news(players, fresh)
        self.assertEqual(set(got), {"a"})
        row = dict(zip(ledger.NEWS_FIELDS, got["a"]))
        self.assertEqual((row["injury_status"], row["news_updated"], row["depth_chart_order"]), ("Questionable", 5, 1))

    def test_main_records_signals_next_to_the_board(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            b = Path(d) / "board.json"
            b.write_text(json.dumps(board(10.0, 12.0)))
            (Path(d) / ledger.SIGNALS_FILE).write_text(json.dumps(
                {"season": 2026, "week": 12, "experts_date": "2026-11-20", "ecr": {"a": {"pos": "WR", "wk": 1.0}}}))
            argv = sys.argv
            sys.argv = ["ledger.py", "update", str(b), str(Path(d) / "led")]
            try:
                ledger.main()
            finally:
                sys.argv = argv
            self.assertIn("2026-11-20", ledger.load_signals(Path(d) / "led", 2026, 12)["ecr"])

    def test_provider_reads_recorded_scrapes(self):
        import ecr_hist
        with tempfile.TemporaryDirectory() as d:
            ledger.update_signals({"season": 2026, "week": 14, "experts_date": "2026-12-04",
                                   "ecr": {"x1": {"pos": "WR", "wk": 2.0}, "x2": {"pos": "WR", "wk": 1.0}}},
                                  Path(d), now=at("2026-12-04T09:00:00Z"))
            e = ecr_hist.provider(cache_dir=Path(d) / "nocache", ledger_dir=Path(d))
            if e is None:
                self.skipTest("no committed ECR history")
            f = e.features("x1", "WR", 2026, "2026-12-06")
            self.assertAlmostEqual(f["ecr_wk_l"], math.log(2))
            self.assertIn("ledger 2026-12-04", e.sources)

    def test_records_benchmarks_and_which_model_published(self):
        b = board(10.0, 12.0)
        b["players"][0].update(sleeper_pts=11.5, own_pts=9.8, mean_pts=11.0)
        b["model"] = {"matrix": {"own_switch": {"WR": True, "RB": False}}}
        b["players"][0]["matrix"] = {"intercept": 1.0, "factors": [], "fit": "median"}   # own_model.fit_label
        b["waivers"] = {"targets": [{"player_id": "t", "name": "Tgt", "pos": "TE", "this_week": 8.3,
                                     "sleeper_pts": 10.6, "gain": 1.2, "bid": {"suggested": 3}}]}
        with tempfile.TemporaryDirectory() as d:
            rec = ledger.update(b, Path(d), now=at("2026-11-26T10:00:00Z"))
            a, bb = rec["players"]["a"], rec["players"]["b"]
            self.assertEqual((a["sleeper_pts"], a["own_pts"], a["mean_pts"]), (11.5, 9.8, 11.0))
            self.assertIs(a["own_model"], True)
            self.assertEqual((a["own_fit"], bb["own_fit"]), ("median", None))     # how our number was fitted
            self.assertNotIn("fit", a["matrix"])
            self.assertIs(bb["own_model"], False)
            t = rec["decisions"]["waiver_targets"][0]
            self.assertEqual((t["pos"], t["this_week"], t["sleeper_pts"], t["bid"]), ("TE", 8.3, 10.6, 3))
            # An older board without the switch block records "unknown", not False.
            rec = ledger.update(board(10.0, 12.0, "2026-11-26T11:00:00Z"), Path(d) / "x", now=at("2026-11-26T11:00:00Z"))
            self.assertIsNone(rec["players"]["a"]["own_model"])

    def test_missing_week_is_none(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(ledger.load(Path(d), 2026, 3))
            self.assertEqual(ledger.published(Path(d), 2026, 3), {})


class GradeLedger(unittest.TestCase):
    """scripts/grade_ledger.py: grading what the site published (offline, synthetic)."""
    SCORING = {"rec": 1.0, "rec_yd": 0.1, "rec_td": 6.0, "rush_yd": 0.1, "pass_yd": 0.04, "pass_td": 4.0}
    NOW = at("2026-12-01T12:00:00Z")

    def entry(self, name, pos, exp, ko="2026-11-29T18:00:00Z", pub="2026-11-29T16:00:00Z", **kw):
        e = {"name": name, "pos": pos, "team": kw.pop("team", "AAA"), "opp": kw.pop("opp", "BBB"),
             "kickoff_utc": ko, "exp_pts": exp, "healthy_pts": exp, "p_play": 1.0, "published_at": pub,
             "range": {"p10": exp * 0.3, "p50": exp, "p90": exp * 2}, "frozen": True, "slot": "BN",
             "suggested": "bench"}
        e.update(kw)
        return e

    def test_grades_our_model_by_fit(self):
        """The ledger's own_fit splits our model's rows, so a median fit is graded apart from the mean
        fit + shift (and from a fallback build)."""
        import grade_ledger as G
        rows = [dict(pos="TE", week=12, projection=8.0, actual=6.0 + i, played=True, own_model=True, own_fit=f,
                     p_play=1.0, p10=2.0, p90=15.0, healthy_pts=8.0, sleeper=7.0, own_pts=8.0, mean_pts=9.0,
                     frozen=True, left_roster=False, name=f"T{i}", slot="BN", suggested="bench")
                for i, f in enumerate(("median", "median", "mean_shift", "mean_shift_fallback", None))]
        for i, r in enumerate(rows):
            r.update(cluster=f"g{i}", sleeper_src="ledger")
        by = G.grade(rows)["by_model"]["TE"]
        self.assertEqual(by["own_model"]["n"], 5)
        self.assertEqual((by["own_model (median)"]["n"], by["own_model (mean_shift)"]["n"],
                          by["own_model (mean_shift_fallback)"]["n"]), (2, 1, 1))

    def test_a_game_is_graded_when_final_on_the_shared_clock(self):
        """J7: pending until kickoff + gameclock.GAME_LENGTH (4 h), graded at that instant."""
        import grade_ledger as G
        import gameclock as GC
        ko = at("2026-11-29T18:00:00Z")
        rec = {"players": {"a": self.entry("A", "WR", 8.0, ko="2026-11-29T18:00:00Z")}}
        stats = {"a": {"gp": 1, "rec": 4}}
        for now, graded in ((ko - GC.GAME_LENGTH, False), (ko + GC.GAME_LENGTH - (GC.GAME_LENGTH / 480), False),
                            (ko + GC.GAME_LENGTH, True)):
            rows, pending = G.player_rows(2026, 12, rec, stats, self.SCORING, now)
            self.assertEqual((len(rows), len(pending)), (1, 0) if graded else (0, 1), now)
        self.assertEqual(GC.GAME_LENGTH.total_seconds(), 4 * 3600)

    def test_rows_score_actuals_pending_dnp_and_benchmark(self):
        import grade_ledger as G
        rec = {"players": {
            "w1": self.entry("Catcher", "WR", 10.0, sleeper_pts=12.0),
            "w2": self.entry("Sat", "WR", 8.0, p_play=0.5),                         # inactive: scores 0
            "w3": self.entry("Late", "WR", 9.0, ko="2026-12-01T10:00:00Z"),           # not final yet
            "w4": self.entry("Dropped", "WR", 7.0, frozen=False),                     # left before kickoff
            "ir": self.entry("Hurt", "WR", 0.0, p_play=None, slot="IR"),
            "w5": self.entry("Afterwards", "WR", 7.0, pub="2026-11-29T19:00:00Z")}}   # published after kickoff
        stats = {"w1": {"gp": 1, "rec": 5, "rec_yd": 80, "rec_td": 1}, "w2": {"gms_active": 1},
                 "w4": {"gp": 1, "rec": 2, "rec_yd": 10}}
        proj = {"w2": {"pts_ppr": 9.0, "rec": 4, "rec_yd": 50}, "w4": {"adp_dd_ppr": 1000}}
        rows, pending = G.player_rows(2026, 12, rec, stats, self.SCORING, self.NOW, proj)
        by = {r["id"]: r for r in rows}
        self.assertEqual(set(by), {"w1", "w2", "w4"})
        self.assertEqual({p["id"] for p in pending}, {"w3", "w5"})
        self.assertAlmostEqual(by["w1"]["actual"], 19.0)
        self.assertEqual((by["w2"]["actual"], by["w2"]["played"]), (0.0, False))
        self.assertEqual((by["w1"]["sleeper"], by["w1"]["sleeper_src"]), (12.0, "ledger"))   # the published one first
        self.assertEqual((by["w2"]["sleeper"], by["w2"]["sleeper_src"]), (9.0, "file_after_kickoff"))
        self.assertIsNone(by["w4"]["sleeper"])          # Sleeper's file holds no projection: not compared
        self.assertTrue(by["w4"]["left_roster"])
        self.assertFalse(by["w1"]["left_roster"])

    def test_summary_bias_under_coverage_and_sleeper_gain(self):
        import grade_ledger as G
        rows = []
        for i, (proj, act, slp) in enumerate([(10, 14, 16), (10, 6, 13), (8, 9, 9), (12, 30, 13), (5, 4, 7), (9, 9.5, 11)]):
            rows.append({"projection": proj, "actual": act, "played": True, "p_play": 1.0, "p10": proj * 0.5,
                         "p90": proj * 2, "sleeper": slp, "sleeper_src": "ledger", "cluster": f"g{i}"})
        s = G.summarize(rows)
        self.assertAlmostEqual(s["bias"], round((4 - 4 + 1 + 18 - 1 + 0.5) / 6, 2))
        self.assertAlmostEqual(s["under"], 2 / 6, places=3)       # 6 < 10 and 4 < 5
        self.assertAlmostEqual(s["coverage"], 5 / 6, places=3)    # 30 is above 24
        ours = sum(abs(r["projection"] - r["actual"]) for r in rows) / 6
        theirs = sum(abs(r["sleeper"] - r["actual"]) for r in rows) / 6
        self.assertAlmostEqual(s["sleeper"]["gain"], round(theirs - ours, 2))   # + = ours more accurate
        self.assertGreater(s["sleeper"]["gain"], 0)
        self.assertEqual(G.summarize([]), {"n": 0})

    def test_which_model_published(self):
        import grade_ledger as G
        self.assertIs(G.on_own_model({"pos": "QB", "published_at": "2026-11-26T12:30:00Z"}), True)
        self.assertIs(G.on_own_model({"pos": "QB", "published_at": "2026-11-26T11:00:00Z"}), False)
        self.assertIs(G.on_own_model({"pos": "RB", "published_at": "2026-11-29T16:00:00Z"}), False)
        # The ledger's own flag wins over the timeline.
        self.assertIs(G.on_own_model({"pos": "RB", "published_at": "2026-11-29T16:00:00Z", "own_model": True}), True)

    def test_switch_jump_is_the_same_player_either_side_of_the_switch(self):
        import grade_ledger as G
        v1 = {"players": {"q": self.entry("Q", "QB", 20.0, ko="2026-11-27T01:00:00Z", pub="2026-11-26T10:00:00Z"),
                          "r": self.entry("R", "RB", 10.0, pub="2026-11-26T10:00:00Z")}}
        v2 = {"players": {"q": self.entry("Q", "QB", 18.0, ko="2026-11-27T01:00:00Z", pub="2026-11-26T12:30:00Z"),
                          "r": self.entry("R", "RB", 11.0, pub="2026-11-26T12:30:00Z")}}
        v3 = {"players": {"q": self.entry("Q", "QB", 99.0, ko="2026-11-27T01:00:00Z", pub="2026-11-27T02:00:00Z")}}
        jumps = G.switch_jumps([v1, v2, v3])
        self.assertEqual([(j["name"], j["before"], j["after"], j["pct"]) for j in jumps], [("Q", 20.0, 18.0, -10.0)])

    def test_lineups_owner_board_followed_and_best(self):
        import grade_ledger as G
        slots = ["QB", "RB", "WR", "TE", "FLEX", "K", "DEF", "BN", "BN"]
        early, late = "2026-11-29T18:00:00Z", "2026-11-29T21:25:00Z"
        P = {"qb": self.entry("QB1", "QB", 20, ko=early, suggested="start"),
             "rb1": self.entry("RB1", "RB", 13, ko=early, suggested="start"),
             "rb2": self.entry("RB2", "RB", 11, ko=early, suggested="start"),     # board: start at FLEX
             "te1": self.entry("TE1", "TE", 10, ko=early, suggested="start"),     # board: start at TE
             "wr1": self.entry("WR1", "WR", 12, ko=early, suggested="start"),
             "wr2": self.entry("WR2", "WR", 10, ko=late, suggested="start"),      # "start" only because the owner
             "te2": self.entry("TE2", "TE", 9, ko=late, suggested="start"),       # ignored the earlier call
             "k": self.entry("K", "K", 8, ko=early, suggested="start"),
             "d": self.entry("D", "DEF", 7, ko=early, suggested="start")}
        actual = {"qb": 27.3, "rb1": 4.0, "rb2": 11.9, "te1": 10.8, "wr1": 11.7, "wr2": 5.8, "te2": 6.8, "k": 9, "d": 8}
        owner = {"players": list(P), "starters": ["qb", "rb1", "wr1", "te2", "wr2", "k", "d"], "points": 73.6}
        g = G.lineup_grade({"players": P, "decisions": {"lineup": []}}, actual, set(), owner, slots)
        self.assertEqual(set(g["board_followed"]["ids"]), {"qb", "rb1", "rb2", "te1", "wr1", "k", "d"})
        self.assertAlmostEqual(g["board_followed"]["points"] - g["owner"]["points"], 11.9 + 10.8 - 5.8 - 6.8)
        self.assertAlmostEqual(g["best"]["points"], 27.3 + 11.9 + 11.7 + 10.8 + 6.8 + 9 + 8)   # TE2 at FLEX
        self.assertEqual({c["name"] for c in g["disagreements"]}, {"RB2", "TE1", "WR2", "TE2"})

    def test_rostered_at_undoes_later_moves(self):
        import grade_ledger as G
        rosters = [{"players": ["a", "new"]}, {"players": ["b"]}]
        t0 = at("2026-11-26T00:00:00Z")
        tx = [{"status": "complete", "status_updated": (t0.timestamp() + 3600) * 1000, "adds": {"new": 1}, "drops": {"old": 1}},
              {"status": "complete", "status_updated": (t0.timestamp() - 3600) * 1000, "adds": {"a": 1}, "drops": None},
              {"status": "failed", "status_updated": (t0.timestamp() + 7200) * 1000, "adds": {"zzz": 1}, "drops": None}]
        self.assertEqual(G.rostered_at(rosters, tx, t0), {"a", "b", "old"})


class PublishedWhyTable(unittest.TestCase):
    """The "Why X pts" table and the mean come from the model that published the projection: a
    played player's entry is frozen with them, and an older entry without them shows none rather
    than this build's model beside the published number (review, 30 Nov 2026)."""

    KO = "2026-10-11T17:00:00Z"             # fixture Week 5: BBB at AAA

    @staticmethod
    def vals(healthy: float, mean_gap: float) -> dict:
        # intercept + factor points = healthy, as the matrix and the own model build them
        return {"healthy": healthy, "p_play": 1.0, "value": healthy, "mean": healthy + mean_gap, "base": healthy,
                "intercept": 9.0, "factors": [{"factor": "tgt", "label": "Targets", "value": 6.0,
                                               "points": round(healthy - 9.0 - 0.5, 2)},
                                              {"factor": "calib", "label": "Median calibration", "value": -0.5,
                                               "points": 0.5}]}

    def test_why_table_adds_up_and_old_entries_load(self):
        import json
        from unittest import mock
        sys.path.insert(0, str(ROOT / "tests"))
        import fixtures
        import model
        ids = ["1", "2", "3", "4", "5", "6", "7", "11"]
        published = {i: self.vals(10.0 + int(i), 1.5) for i in ids}     # the model before kickoff
        now = {i: self.vals(14.0 + int(i), 3.0) for i in ids}           # another model, run later
        pre_board = {"season": 2026, "week": 5, "generated_at": "2026-10-11T16:47:00Z", "first_lock_utc": self.KO,
                     "players": [{"id": i, "pos": "WR", "kickoff_utc": self.KO, "exp_pts": v["value"],
                                  "healthy_pts": v["healthy"], "mean_pts": v["mean"], "p_play": 1.0,
                                  "matrix": {"factors": v["factors"], "intercept": v["intercept"], "base": v["base"]}}
                                 for i, v in published.items() if i in ("1", "4", "6")]}
        with tempfile.TemporaryDirectory() as d:
            ledger.update(pre_board, Path(d), now=at("2026-10-11T16:47:00Z"))
            path = ledger.path_for(Path(d), 2026, 5)
            rec = json.loads(path.read_text())
            self.assertEqual(set(rec["players"]["1"]["matrix"]), {"factors", "intercept"})
            for k in ("matrix", "mean_pts"):            # "6" as recorded before they were frozen
                del rec["players"]["6"][k]
            path.write_text(json.dumps(rec))
            entries = ledger.pregame_entries(Path(d), 2026, 5)
        self.assertEqual(set(entries), {"1", "4", "6"})   # the old-format entry still loads
        inp = fixtures.inputs()
        inp.now = datetime(2026, 10, 11, 22, 0, tzinfo=timezone.utc)   # AAA-BBB over; CCC plays Monday
        inp.matrix = object()
        inp.published = entries
        with mock.patch("matrix.live", return_value=(now, {"rows": 1, "importance": {}, "choice": {}})), \
                mock.patch("matrix.live_pregame", return_value={i: now[i] for i in ids}):
            b = model.build_board(inp)
        p = {x["id"]: x for x in b["players"]}
        self.assertEqual(p["1"]["pregame"]["source"], "ledger")
        checked = 0
        for x in b["players"]:
            fs = (x.get("matrix") or {}).get("factors")
            if isinstance(fs, list):
                checked += 1
                self.assertAlmostEqual(x["matrix"]["intercept"] + sum(f["points"] for f in fs), x["healthy_pts"],
                                       delta=0.1, msg=x["name"])
        self.assertGreaterEqual(checked, 4)            # ledger, recomputed and not-yet-started players
        self.assertEqual((p["1"]["healthy_pts"], p["1"]["mean_pts"]), (11.0, 12.5))   # published model's mean
        self.assertEqual(p["7"]["healthy_pts"], 21.0)                                 # not started: now
        # Old entry: the published projection, but no factors and no mean from today's model.
        self.assertEqual(p["6"]["healthy_pts"], 16.0)
        self.assertIsNone(p["6"]["matrix"]["factors"])
        self.assertNotIn("mean_pts", p["6"])


if __name__ == "__main__":
    unittest.main()
