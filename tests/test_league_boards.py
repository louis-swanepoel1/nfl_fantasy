"""Every league member's board (scripts/league_boards.py): league-wide work once, a board per
roster, and the owner first (owner, 30 Nov 2026). Offline, synthetic league (tests/fixtures.py).
    python -m unittest tests.test_league_boards -v
"""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import fixtures  # noqa: E402
import kdef  # noqa: E402
import league_boards as LB  # noqa: E402
import league_sim as LS  # noqa: E402
import wrap as W  # noqa: E402
from model import Ctx, build_board  # noqa: E402

OWNER = 1


def dump(b: dict) -> str:
    return json.dumps(b, sort_keys=True, default=str)


def run_league(tmp: Path, build=build_board, seconds: float = 60.0, per_team: float = 60.0):
    """The build's order: the owner's board, written, then the others on the same Ctx."""
    inp = fixtures.league_inputs()
    base = list(inp.warnings)
    inp.all_teams = seconds > 0
    ctx = Ctx(inp)
    owner = build_board(inp, ctx)
    LB.write_board(owner, OWNER, tmp / "boards", tmp / "store")
    written = (tmp / "boards" / f"{OWNER}.json").read_text()
    status = LB.build_others(inp, ctx, tmp / "boards", OWNER, base, seconds, store=tmp / "store",
                             build=build, per_team=per_team, log=lambda *_: None)
    idx = LB.teams_index(inp, OWNER, status, tmp / "boards", store=tmp / "store")
    return inp, ctx, owner, written, status, idx


class Split(unittest.TestCase):
    def test_owner_board_unchanged_by_the_split(self):
        alone = build_board(fixtures.league_inputs())
        with tempfile.TemporaryDirectory() as d:
            _, _, owner, written, status, _ = run_league(Path(d))
            self.assertTrue(status[2]["built"])
            self.assertEqual(dump(owner), dump(alone))
            # Building the other team afterwards doesn't touch what was written for the owner.
            self.assertEqual(written, (Path(d) / "boards" / "1.json").read_text())
            self.assertEqual(json.loads(written)["team"], {"name": "Questionable at Best", "roster_id": 1})

    def test_each_team_gets_its_own_board(self):
        with tempfile.TemporaryDirectory() as d:
            run_league(Path(d))
            b = json.loads((Path(d) / "boards" / "2.json").read_text())
        self.assertEqual(b["team"], {"name": "Rivals", "roster_id": 2})
        self.assertEqual({p["id"] for p in b["players"]}, set(fixtures.RIVAL_ROSTER))
        self.assertTrue({x["player_id"] for x in b["lineup"] if x["player_id"]} <= set(fixtures.RIVAL_ROSTER))
        text = json.dumps(b)
        self.assertNotIn("Questionable at Best", json.dumps({k: v for k, v in b.items() if k != "waivers"}))
        self.assertIn("Rivals", text)
        # Waivers: the other team's own moves, and its row marked "me" in the league FAAB table.
        mine = [x for x in (b.get("waivers") or {}).get("league", []) if x.get("me")]
        self.assertEqual([x["roster_id"] for x in mine], [2])
        self.assertTrue(all(t["player_id"] not in fixtures.RIVAL_ROSTER
                            for t in (b.get("waivers") or {}).get("targets", [])))

    def test_league_wide_work_runs_once(self):
        calls = {"k": 0}
        real = kdef.KickerModel

        def counting(ctx):
            calls["k"] += 1
            return real(ctx)
        with tempfile.TemporaryDirectory() as d, mock.patch.object(kdef, "KickerModel", counting):
            run_league(Path(d))
        self.assertEqual(calls["k"], 1)

    def test_shared_is_computed_once_and_not_cached_on_failure(self):
        ctx = Ctx(fixtures.inputs())
        n = {"ok": 0, "bad": 0}

        def ok():
            n["ok"] += 1
            return 7

        def bad():
            n["bad"] += 1
            raise ValueError("x")
        import model
        self.assertEqual(model.shared(ctx, "a", ok), 7)
        self.assertEqual(model.shared(ctx, "a", ok), 7)
        for _ in range(2):
            with self.assertRaises(ValueError):
                model.shared(ctx, "b", bad)
        self.assertEqual(n, {"ok": 1, "bad": 2})


class OwnerFirst(unittest.TestCase):
    def test_failing_other_team_keeps_owner_and_last_good_board(self):
        def build(inp, ctx):
            if inp.roster_id != OWNER:
                raise RuntimeError("boom")
            return build_board(inp, ctx)
        with tempfile.TemporaryDirectory() as d:
            store = Path(d) / "store"
            store.mkdir()
            (store / "2.json").write_text(json.dumps({"generated_at": "2026-10-08T04:10:00Z", "team": {"roster_id": 2}}))
            _, _, owner, written, status, idx = run_league(Path(d), build=build)
            self.assertEqual(status[2]["built"], False)
            self.assertIn("failed", status[2]["reason"])
            self.assertTrue((Path(d) / "boards" / "1.json").exists())
            # The last good board is served, marked stale.
            self.assertTrue((Path(d) / "boards" / "2.json").exists())
        t2 = next(t for t in idx["teams"] if t["roster_id"] == 2)
        self.assertEqual((t2["board"], t2["stale"], t2["built_at"]), (True, True, "2026-10-08T04:10:00Z"))
        t1 = next(t for t in idx["teams"] if t["roster_id"] == 1)
        self.assertEqual((t1["board"], t1["stale"]), (True, False))

    def test_team_without_any_board_is_listed_without_one(self):
        def build(inp, ctx):
            raise RuntimeError("boom")
        with tempfile.TemporaryDirectory() as d:
            _, _, _, _, _, idx = run_league(Path(d), build=build)
        t2 = next(t for t in idx["teams"] if t["roster_id"] == 2)
        self.assertEqual((t2["board"], t2["stale"], t2["built_at"]), (False, True, None))

    @unittest.skipUnless(hasattr(__import__("signal"), "setitimer"), "needs SIGALRM")
    def test_slow_other_team_times_out(self):
        def build(inp, ctx):
            if inp.roster_id != OWNER:
                time.sleep(5)
            return build_board(inp, ctx)
        with tempfile.TemporaryDirectory() as d:
            t0 = time.monotonic()
            _, _, _, _, status, idx = run_league(Path(d), build=build, per_team=0.3)
            self.assertLess(time.monotonic() - t0, 4.0)
        self.assertEqual(status[2], {"built": False, "reason": "timed out: _Timeout"})
        self.assertTrue(next(t for t in idx["teams"] if t["roster_id"] == 2)["stale"])

    def test_owner_only_build_skips_others(self):
        with tempfile.TemporaryDirectory() as d:
            _, _, _, _, status, idx = run_league(Path(d), seconds=0)
            self.assertFalse((Path(d) / "boards" / "2.json").exists())
        self.assertEqual(status[2], {"built": False, "reason": "skipped: owner-only build"})
        self.assertEqual([t["roster_id"] for t in idx["teams"]], [1, 2])
        self.assertEqual(idx["owner_roster_id"], 1)

    def test_fast_build_gives_others_the_full_time(self):
        # Reversed by board parity round 2 (was test_fast_build_gives_others_no_time): fast builds build every board.
        with mock.patch.dict(os.environ, {"FAST_BUILD": "1", "OTHER_TEAMS_BUDGET": ""}):
            self.assertEqual(LB.budget(), LB.FULL_BUDGET)
        with mock.patch.dict(os.environ, {"FAST_BUILD": "0", "OTHER_TEAMS_BUDGET": ""}):
            self.assertEqual(LB.budget(), LB.FULL_BUDGET)
        with mock.patch.dict(os.environ, {"FAST_BUILD": "1", "OTHER_TEAMS_BUDGET": "120"}):
            self.assertEqual(LB.budget(), 120.0)

    def test_budget_runs_out_before_the_next_team(self):
        clock = iter([0.0, 100.0, 100.0, 100.0])
        with tempfile.TemporaryDirectory() as d:
            inp = fixtures.league_inputs()
            status = LB.build_others(inp, Ctx(inp), Path(d), OWNER, [], 50.0, store=None,
                                     build=lambda i, c: {}, clock=lambda: next(clock), log=lambda *_: None)
        self.assertEqual(status[2], {"built": False, "reason": "skipped: time budget"})

    def test_main_writes_owner_board_even_if_others_crash(self):
        import build_board as BB
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "board.json"
            with mock.patch.object(BB, "gather", lambda **kw: fixtures.league_inputs()), \
                    mock.patch.object(LB, "STORE", Path(d) / "store"), \
                    mock.patch.object(LB, "build_others", side_effect=RuntimeError("boom")), \
                    mock.patch.object(sys, "argv", ["build_board.py", "--out", str(out), "--others-budget", "60"]), \
                    mock.patch("builtins.print"):
                BB.main()
            self.assertEqual(json.loads(out.read_text())["team"]["roster_id"], 1)
            self.assertEqual(json.loads((Path(d) / "boards" / "1.json").read_text())["team"]["roster_id"], 1)
            idx = json.loads((Path(d) / "teams.json").read_text())
        self.assertEqual([(t["roster_id"], t["stale"]) for t in idx["teams"]], [(1, False), (2, True)])

    def test_a_test_build_never_writes_the_real_board_store(self):
        """Review, 13 Dec 2026: build_others and teams_index bound STORE (.cache/boards) as a default
        argument at import, so a test that patched LB.STORE still wrote its synthetic other-team board
        into the real store, where a build that doesn't rebuild that team would publish it as the team's
        last good board. The default store is read at call time."""
        import build_board as BB
        real = LB.STORE

        def snap():
            return sorted((p.name, p.stat().st_mtime_ns, p.stat().st_size) for p in real.glob("*.json")) \
                if real.is_dir() else None
        before = snap()
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "board.json"
            with mock.patch.object(BB, "gather", lambda **kw: fixtures.league_inputs()), \
                    mock.patch.object(LB, "STORE", Path(d) / "store"), \
                    mock.patch.object(sys, "argv", ["build_board.py", "--out", str(out), "--others-budget", "60"]), \
                    mock.patch("builtins.print"):
                BB.main()
            self.assertTrue((Path(d) / "store" / "2.json").exists())     # the other team's board went to the patched store
        self.assertEqual(snap(), before)


class SharedPieces(unittest.TestCase):
    def test_one_simulation_gives_every_team_its_own_swing(self):
        teams = [11, 12, 13, 14]
        sched = [{"week": 13, "pairs": [(11, 12), (13, 14)]}, {"week": 14, "pairs": [(11, 13), (12, 14)]}]
        results = [{"week": 12, "pairs": [(11, 14), (12, 13)], "points": {11: 120, 12: 100, 13: 90, 14: 110}}]
        dists = {w: {t: (100 + t - 12, 20.0) for t in teams} for w in range(13, 18)}
        st = {"playoff_teams": 2, "playoff_week_start": 15}
        both = LS.simulate(teams, sched, results, dists, st, n=800, seed=7, my=11, views=teams)
        for t in teams:
            alone = LS.simulate(teams, sched, results, dists, st, n=800, seed=7, my=t)
            self.assertEqual(alone["teams"], both["teams"])
            for k in ("path", "swing", "playoff_swing"):
                self.assertEqual(alone[k], both["views"][t][k], (t, k))
        self.assertEqual(both["path"], both["views"][11]["path"])

    def test_league_view_switches_me(self):
        blk = {"teams": [{"roster_id": 1, "me": True}, {"roster_id": 2, "me": False}], "swing": ["a"],
               "playoff_swing": [], "path": {"likely": 1},
               "views": {1: {"swing": ["a"], "playoff_swing": [], "path": {"likely": 1}},
                         2: {"swing": ["b"], "playoff_swing": ["p"], "path": {"likely": 2}}}}
        v = LS.league_view(blk, 2)
        self.assertEqual([t["me"] for t in v["teams"]], [False, True])
        self.assertEqual((v["swing"], v["playoff_swing"], v["path"]), (["b"], ["p"], {"likely": 2}))
        self.assertNotIn("views", v)
        self.assertEqual(blk["teams"][0]["me"], True)   # the shared block is untouched

    def test_wrap_for_roster(self):
        w = {"week": 12, "lineup": {"result": "won"}, "players": [1], "scenarios": ["x"], "accuracy": {"WR": 1},
             "by_roster": {"2": {"lineup": {"result": "lost"}, "players": [2], "scenarios": ["y"]}}}
        own = W.for_roster(w, 1, 1)
        self.assertEqual((own["lineup"], own["players"]), ({"result": "won"}, [1]))
        self.assertNotIn("by_roster", own)
        other = W.for_roster(w, 2, 1)
        self.assertEqual((other["lineup"], other["players"], other["accuracy"]), ({"result": "lost"}, [2], {"WR": 1}))
        # The owner's goes through for_roster too (board parity row 10): no other team's part, his guard notes kept.
        w["scorecard"] = {"warnings": [{"message": "Guard: switch it off?", "guard": "x"}, {"message": "other"}]}
        own = W.for_roster(w, 1, 1)
        self.assertNotIn("by_roster", own)
        self.assertEqual(len(own["scorecard"]["warnings"]), 2)
        self.assertEqual(W.for_roster(w, 2, 1)["scorecard"]["warnings"], [{"message": "other"}])
        self.assertIn("by_roster", w, "the league's wrap itself is untouched")
        none = W.for_roster(w, 3, 1)   # missing from an older cache: the league part only
        self.assertEqual((none["lineup"], none["players"], none["scenarios"]), (None, [], []))
        self.assertIsNone(W.for_roster(None, 2, 1))


class Parity(unittest.TestCase):
    """Board parity round 2 (reports/board_parity.md 3.2, tests 2-4 and 7; owner, 29 Dec 2026: "Same look, same
    schedule (Recommended)", "Two publishes (Recommended)"): every board on every build, the same trade search."""

    def test_fast_build_builds_the_others(self):
        with mock.patch.dict(os.environ, {"OTHER_TEAMS_BUDGET": ""}):
            fast, full = LB.budget(fast=True), LB.budget(fast=False)
        self.assertGreater(full, 0)
        self.assertEqual(fast, full)

    def test_a_skipped_team_is_a_fault_not_the_schedule(self):
        """A default build (no replay, no --others-budget 0), fast or full, leaves no row stale or 'skipped:'."""
        for fast in ("1", "0"):
            with mock.patch.dict(os.environ, {"FAST_BUILD": fast, "OTHER_TEAMS_BUDGET": ""}), \
                    tempfile.TemporaryDirectory() as d:
                _, _, _, _, status, idx = run_league(Path(d), seconds=LB.budget())
            rows = [t for t in idx["teams"] if t["roster_id"] != OWNER]
            self.assertTrue(rows)
            for t in rows:
                self.assertFalse(t["stale"], (fast, t))
                self.assertFalse(str(t.get("reason") or "").startswith("skipped:"), (fast, t))

    def test_other_teams_get_the_same_trade_search_time(self):
        import trade_tools
        inp = fixtures.league_inputs()
        users = {u["user_id"]: u for u in (inp.users or (inp.waiver or {}).get("users") or [])}
        other = next(r for r in LB.rosters_of(inp) if r["roster_id"] != OWNER)
        self.assertEqual(LB.team_inputs(inp, other, users, [], None).trade_budget, trade_tools.TIME_BUDGET)

    def test_others_only_run_never_rewrites_the_owners_board(self):
        """--others-only (CI's second step, after the owner's deploy) never writes data/board.json, the ledger's
        copy, the owner's data/boards file or the signals; exits 0 even when every other team fails."""
        import build_board as BB

        def fails(*a, **k):
            raise RuntimeError("every other team fails")
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "boards").mkdir()
            owner_files = {d / "board.json": b'{"owner": "board"}\n', d / BB.LEDGER_BOARD: b'{"ledger": 1}',
                           d / "boards" / "1.json": b'{"owner": "site copy"}', d / "signals.json": b'{"s": 1}',
                           d / "usage.json": b'{"u": 1}'}
            for f, b in owner_files.items():
                f.write_bytes(b)
            with mock.patch.object(BB, "gather", lambda **kw: fixtures.league_inputs()), \
                    mock.patch.object(LB, "STORE", d / "store"), \
                    mock.patch.object(BB, "board_with_clock", side_effect=fails), \
                    mock.patch.object(sys, "argv", ["build_board.py", "--out", str(d / "board.json"), "--others-only"]), \
                    mock.patch("builtins.print"):
                try:
                    BB.main()
                except SystemExit as e:
                    self.assertIn(e.code, (0, None))
            for f, b in owner_files.items():
                self.assertEqual(f.read_bytes(), b, f.name)
            idx = json.loads((d / "teams.json").read_text())
        rows = {t["roster_id"]: t for t in idx["teams"]}
        self.assertEqual(rows[1]["stale"], False)
        self.assertTrue(rows[2]["stale"])
        self.assertTrue(str(rows[2]["reason"]).startswith("failed:"), rows[2])


if __name__ == "__main__":
    unittest.main()


def key_tree(v, depth: int = 4):
    """A board's shape: dict keys to `depth`, lists merged over their dict elements, every scalar one leaf."""
    if depth == 0:
        return "."
    if isinstance(v, dict):
        return {k: key_tree(x, depth - 1) for k, x in v.items()}
    if isinstance(v, list):
        merged = {}
        for x in v:
            t = key_tree(x, depth - 1)
            if isinstance(t, dict):
                merged.update({k: merged.get(k) if merged.get(k) not in (None, ".") else t[k] for k in t})
        return ["list", merged] if merged else ["list"]
    return "."


def tree_diff(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b:
                out.append(f"{path}.{k}")
            else:
                out += tree_diff(a[k], b[k], f"{path}.{k}")
        return out
    if isinstance(a, list) and isinstance(b, list):
        return tree_diff(a[1] if len(a) > 1 else {}, b[1] if len(b) > 1 else {}, path + "[]")
    return [] if a == b else [path]


class SameFields(unittest.TestCase):
    """Board parity round 2, task 2 (reports/board_parity.md 3.2 tests 10, 12, 13; owner, 29 Dec 2026: "Other teams'
    boars should look the same as mine. Work it as a template"; the parity set's two owner-only items: season-guard
    lines and a config.json trade watch list). One build of the fixture league through build_board.main."""
    SHARED_CTX = "Shared: raised while building the league's Ctx."
    SHARED_LAZY = "Shared: later-week lines use today's estimate."
    ROSTER_ONLY = "Roster only: the owner's roster note."
    GUARD = "Season guard: a change ran below z -2. Switch it off?"
    SAME_ROSTER = False

    @classmethod
    def setUpClass(cls):
        import build_board as BB
        import season_guard
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        out = d / "board.json"
        wrap = {"season": 2026, "week": 12, "lineup": {"result": "won"}, "players": [{"name": "A"}],
                "scenarios": ["owner's"], "accuracy": {"WR": {"n": 1}},
                "scorecard": {"warnings": [{"message": cls.GUARD, "guard": "g1"}]},
                "by_roster": {"2": {"lineup": {"result": "lost"}, "players": [{"name": "B"}], "scenarios": ["rival's"]}}}

        def gather(**kw):
            inp = fixtures.league_inputs()
            if cls.SAME_ROSTER:      # the same roster state on both boards: roster 2 holds the owner's players
                r1 = next(r for r in inp.rosters if r["roster_id"] == OWNER)
                r2 = next(r for r in inp.rosters if r["roster_id"] == 2)
                r2.update(players=list(r1.get("players") or []), starters=list(r1.get("starters") or []),
                          reserve=list(r1.get("reserve") or []))
            inp.wrap = json.loads(json.dumps(wrap))
            return inp
        real_init, real_build = Ctx.__init__, BB.board_with_clock

        def init(self, inp, *a, **k):
            real_init(self, inp, *a, **k)
            inp.warnings.append(cls.SHARED_CTX)

        def build(inp, ctx):
            w = ctx.inp.warnings              # like line_estimate: the shared Ctx's inputs, once (deduped)
            if cls.SHARED_LAZY not in w:
                w.append(cls.SHARED_LAZY)
            if inp.roster_id == OWNER:
                inp.warnings.append(cls.ROSTER_ONLY)
            return real_build(inp, ctx)
        with mock.patch.object(BB, "gather", gather), mock.patch.object(LB, "STORE", d / "store"), \
                mock.patch.object(Ctx, "__init__", init), mock.patch.object(BB, "board_with_clock", build), \
                mock.patch.object(season_guard, "owner_warnings", lambda *a, **k: [cls.GUARD]), \
                mock.patch.object(sys, "argv", ["build_board.py", "--out", str(out), "--others-budget", "60"]), \
                mock.patch("builtins.print"):
            BB.main()
        cls.owner = json.loads(out.read_text())
        cls.other = json.loads((d / "boards" / "2.json").read_text())

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_owner_board_carries_no_other_teams_wrap(self):
        self.assertNotIn("by_roster", json.dumps(self.owner.get("wrap")))
        self.assertEqual(self.owner["wrap"]["scenarios"], ["owner's"])
        self.assertEqual(self.other["wrap"]["scenarios"], ["rival's"])

    def test_shared_work_warnings_reach_every_board(self):
        for b in (self.owner, self.other):
            self.assertIn(self.SHARED_CTX, b["warnings"])
            self.assertIn(self.SHARED_LAZY, b["warnings"])
        self.assertIn(self.ROSTER_ONLY, self.owner["warnings"])
        self.assertNotIn(self.ROSTER_ONLY, self.other["warnings"])

    def test_season_guard_line_stays_on_the_owners_board(self):
        self.assertIn(self.GUARD, self.owner["warnings"])
        self.assertNotIn(self.GUARD, self.other["warnings"])
        notes = lambda b: [w.get("message") for w in (b["wrap"].get("scorecard") or {}).get("warnings") or []]
        self.assertEqual((notes(self.owner), notes(self.other)), ([self.GUARD], []))


class SameFieldsSameRoster(SameFields):
    SAME_ROSTER = True

    def test_same_sections_and_fields_on_every_board(self):
        """3.2 test 13: the key tree to depth 4 is the owner's for the same roster state; the parity set's two
        owner-only items (season-guard lines, a config.json trade watch list) are values, not keys."""
        a, b = key_tree(self.owner), key_tree(self.other)
        diff = tree_diff(a, b)
        # The season guard's Wrap note becomes a suggestion on the owner's board only (parity point 1) ...
        guard_only = all(x.get("why") == self.GUARD for x in self.owner["suggestions"].get("wrap") or [])
        allowed = [d for d in diff if d.startswith(".suggestions.wrap") and guard_only]
        # ... and a config.json watch list on his Trades only (parity point 2).
        allowed += [d for d in diff if d.startswith(".trades.targets")]
        self.assertEqual(sorted(set(diff) - set(allowed)), [])
        self.assertTrue(len(diff) < 8, diff)


class WatchList(unittest.TestCase):
    def test_trade_watch_list_is_the_owners_only(self):
        """Parity point 2 (owner, 29 Dec 2026, "All four as recommended"): config.json's trade_targets only on the
        board of config.json's roster_id."""
        import trades
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "config.json").write_text(json.dumps({"roster_id": 11, "trade_targets": ["Some One"]}))
            self.assertEqual(trades.watch_targets(11, root=Path(d)), ["Some One"])
            self.assertEqual(trades.watch_targets(2, root=Path(d)), list(trades.DEFAULT_TARGETS))
            self.assertEqual(trades.watch_targets(None, root=Path(d)), list(trades.DEFAULT_TARGETS))


class FastWrap(unittest.TestCase):
    def test_every_board_gets_its_wrap_review_on_fast_builds(self):
        """Row 24 (reports/board_parity.md 7.1): on the fast path a cached wrap without every team's part gets it
        added (without the experiments), so each other board has its own lineup, players and scenarios."""
        import types
        cached = {"version": W.WRAP_VERSION, "week": 12, "lineup": {"result": "won"}, "players": [1],
                  "scenarios": ["x"], "experiments": ["slow"]}
        part = {"2": {"lineup": {"result": "lost"}, "players": [2], "scenarios": ["y"]}}
        calls = []
        real = W._build
        with tempfile.TemporaryDirectory() as d:
            f = types.SimpleNamespace(cache_dir=Path(d))
            (Path(d) / "wrap_2026_12.json").write_text(json.dumps(cached))

            def inner(*a, **k):
                calls.append(k)
                return {"by_roster": part}
            with mock.patch.object(W, "_build", inner):
                out = real(None, f, "L", OWNER, {}, {}, 2026, 12, any_age=True, all_rosters=[1, 2])
            again = json.loads((Path(d) / "wrap_2026_12.json").read_text())
        self.assertEqual(W.for_roster(out, 2, OWNER)["players"], [2])
        self.assertEqual(out["experiments"], ["slow"])
        self.assertEqual([(k.get("run_experiments"), k.get("use_cache")) for k in calls], [(False, False)])
        self.assertEqual(again.get("by_roster"), part, "kept, so the next fast build reads it")


class PregameStore(unittest.TestCase):
    """Re-check fix round, bug 1 (2 Jan 2027): build_board calls LB.pregame_dir() with no argument
    (read_pregame before the Wrap, keep_pregame after the owner's board), but the default was None,
    so None.parent raised inside a soft guard: the pre-kickoff win chances were never kept and every
    board carried "Pre-kickoff matchup odds unreadable". The default is STORE, read at call time."""

    def test_no_argument_is_beside_the_store(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(LB, "STORE", Path(d) / "store"):
                self.assertEqual(LB.pregame_dir(), Path(d) / "pregame_matchups")
            self.assertEqual(LB.pregame_dir(Path(d) / "other"), Path(d) / "pregame_matchups")

    def test_keep_then_read_through_the_default_dir(self):
        from datetime import datetime, timedelta, timezone
        import wrap_live as WL
        ko = datetime(2026, 12, 6, 18, 0, tzinfo=timezone.utc)
        games = [{"a": 1, "b": 2, "a_win_prob": 0.4, "a_mean": 110.0, "b_mean": 115.0}]
        board = {"season": 2026, "week": 13, "generated_at": "2026-12-06T12:00:00Z",
                 "first_lock_utc": "2026-12-06T18:00:00Z", "team": {"roster_id": 1},
                 "matchup": {"win_prob": 0.4, "league_games": games}}
        with tempfile.TemporaryDirectory() as d, mock.patch.object(LB, "STORE", Path(d) / "store"):
            WL.keep_pregame(board, LB.pregame_dir(), ko - timedelta(hours=6))
            self.assertTrue(any((Path(d) / "pregame_matchups").iterdir()), "kept beside the store")
            got = WL.read_pregame(LB.pregame_dir(), 2026, 13, ko)
        self.assertEqual({r: v["win_prob"] for r, v in got.items()}, {1: 0.4, 2: 0.6})
