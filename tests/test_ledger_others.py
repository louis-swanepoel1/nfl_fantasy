"""The second build's wide-ledger rows (build_board.others_only -> data/ledger_wide_others.json) and their merge
(`ledger.py update-others`): owner, 30 Dec 2026, "Record them in the second build (Recommended)". Pre-registered
primary 'combined_equivalent' (reports/registry/others_ledger_20261230.jsonl): the owner's step then the second
build's merge record what one build of all 12 boards recorded before parity, never touching the owner's records.
Offline, synthetic 12-team league (owner roster 11), numpy-free.
    python -m unittest tests.test_ledger_others -v
"""
import copy
import json
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import ledger  # noqa: E402
import ledger_wide as LW  # noqa: E402
from assets_skip import needs_assets  # noqa: E402

ASSETS = ("data/sim_params.json", "data/range_params.json")


def at(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


OWNER = 11
NOW = "2026-12-16T10:00:00Z"        # the owner's build
MERGE = "2026-12-16T10:40:00Z"      # the second build's doc and its merge
LATER = "2026-12-16T16:10:00Z"      # the next owner build
EARLY = "2026-12-16T10:20:00Z"      # a kickoff between the owner's build and the merge
SUN, MON, THU = "2026-12-20T18:00:00Z", "2026-12-22T01:15:00Z", "2026-12-18T01:15:00Z"
SWITCH = {"WR": True, "RB": True, "TE": True, "QB": True, "DEF": True}

ROSTERS = [{"roster_id": r, "players": [f"p{r}a", f"p{r}b"] + (["KC"] if r == 3 else []), "reserve": []}
           for r in range(1, 13)]
PLAYERS = {}
for r in range(1, 13):
    PLAYERS[f"p{r}a"] = {"full_name": f"A {r}", "position": "WR", "team": "DET"}
    PLAYERS[f"p{r}b"] = {"full_name": f"B {r}", "position": "RB", "team": "CHI"}
for i in range(1, 9):
    PLAYERS[f"f{i}"] = {"full_name": f"Free {i}", "position": "WR" if i % 2 else "RB", "team": "DET" if i % 2 else "CHI"}
PLAYERS["fm"] = {"full_name": "Free M", "position": "WR", "team": "NYJ"}
PLAYERS["fe"] = {"full_name": "Free E", "position": "WR", "team": "ATL"}      # shown by the owner and others
PLAYERS["fe2"] = {"full_name": "Free E2", "position": "RB", "team": "ATL"}    # shown by the others only
PLAYERS["KC"] = {"position": "DEF", "team": "KC", "first_name": "Kansas City", "last_name": "Chiefs"}
GAMES = {("DET", 15): {"opp": "CHI", "kickoff": at(SUN)}, ("CHI", 15): {"opp": "DET", "kickoff": at(SUN)},
         ("NYJ", 15): {"opp": "MIA", "kickoff": at(MON)}, ("MIA", 15): {"opp": "NYJ", "kickoff": at(MON)},
         ("KC", 15): {"opp": "DEN", "kickoff": at(THU)}, ("DEN", 15): {"opp": "KC", "kickoff": at(THU)}}
GAMES_EARLY = {**GAMES, ("ATL", 15): {"opp": "CAR", "kickoff": at(EARLY)},
               ("CAR", 15): {"opp": "ATL", "kickoff": at(EARLY)}}
SLOTS = ["QB", "RB", "WR", "WR", "TE", "FLEX", "K", "DEF", "BN", "BN"]


def values():
    out = {}
    for i, pid in enumerate(sorted(PLAYERS)):
        h = 6.0 + i % 9
        out[pid] = {"healthy": h, "value": h, "mean": h + 0.4, "p_play": 1.0, "own": h, "sleeper": 9.0,
                    "factors": [{"factor": "implied", "label": "Team implied points", "value": 24.5, "points": 0.8}],
                    "intercept": 3.0, "fit": "median"}
    return out


def ctx_inp(now, games=GAMES):
    ctx = SimpleNamespace(matrix_values=values(), cur=SimpleNamespace(games=games))
    inp = SimpleNamespace(season=2026, week=15, now=at(now), sleeper_players=PLAYERS,
                          league={"scoring_settings": {"rec": 1.0}, "roster_positions": SLOTS}, rosters=ROSTERS,
                          waiver=None, roster_id=OWNER, matchups=[], signals={"trending": {"f1": 150, "f5": 40, "fm": 9}})
    return ctx, inp


def board(rid, generated=NOW, shift=0, early=False):
    """One team's board. shift moves the other teams' picks (a later build); early adds the ATL free agents."""
    players = [{"id": f"p{rid}a", "name": f"A {rid}", "pos": "WR", "team": "DET", "kickoff_utc": SUN, "exp_pts": 9.0,
                "suggested": "start", "slot": "WR"},
               {"id": f"p{rid}b", "name": f"B {rid}", "pos": "RB", "team": "CHI", "kickoff_utc": SUN, "exp_pts": 8.0,
                "suggested": "bench" if (rid + shift) % 2 else "start", "slot": "BN"}]
    if rid == 3:
        players.append({"id": "KC", "name": "KC", "pos": "DEF", "team": "KC", "kickoff_utc": THU,
                        "suggested": "start", "slot": "DEF", "ros": {"weekly": {"16": 8.123, "15": 7.987}}})
    me = rid == OWNER
    league = [{"roster_id": i, "faab_left": 250 - 10 * i} for i in range(1, 12)] if me else \
        [{"roster_id": rid, "faab_left": 99}]
    pick = f"f{(rid + shift) % 8 + 1}"
    wv = {"league": league, "targets": [{"player_id": "f1" if me else pick}],
          "spikes": [] if me else [{"player_id": "f1"}],
          "second_look": [{"player_id": "fm"}] if rid == 5 else [],
          "plan": {"steps": [{"add": {"id": "f2" if me else pick}, "drop": {"id": f"p{rid}b"}}]},
          "drop_candidates": [{"player_id": f"p{rid}a"}]}
    if early:
        wv["targets"].append({"player_id": "fe"} if me or rid == 4 else {"player_id": "fe2"})
    return {"season": 2026, "week": 15, "generated_at": generated, "first_lock_utc": THU, "team": {"roster_id": rid},
            "model": {"matrix": {"own_switch": SWITCH}}, "players": players if not me else players[:2],
            "lineup": [], "late_swap": [], "waivers": wv, "matchup": {}}


def others(generated=NOW, shift=0, early=False):
    return [board(r, generated, shift, early) for r in range(1, 13) if r != OWNER]


def weights_entry(b):
    return {"mode": "flat", "week_table": {"15": 1.0}, "rid": (b.get("team") or {}).get("roster_id")}


def doc_of(w):
    d = w.doc()
    if getattr(w, "weights", None):
        d["weights"] = w.weights
    return d


def owner_step(d, now=NOW, games=GAMES, shift=0, early=False):
    ctx, inp = ctx_inp(now, games)
    ob = board(OWNER, now, shift, early)
    w = LW.Collector(ctx, inp, ob, prior_ids=LW.prior_ids(d, 2026, 15))
    return ledger.update(ob, d, now=at(now), wide=doc_of(w))


def others_doc(tmp, made=MERGE, games=GAMES, shift=0, early=False, created=None):
    """The second build's doc, through build_board's own helpers (others_wide, write_others_wide)."""
    import build_board as BB
    ctx, inp = ctx_inp(created or made, games)
    w = BB.others_wide(ctx, inp, OWNER, Path(tmp))
    for b in others(created or made, shift, early):
        w.add_board(b)
    with mock.patch("builtins.print"):
        BB.write_others_wide(w, OWNER, Path(tmp), now=at(made))
    return json.loads((Path(tmp) / LW.LEDGER_WIDE_OTHERS).read_text())


def combined(d, now=NOW, games=GAMES, shift=0, early=False):
    """Before parity: one Collector with all 12 boards, one ledger.update."""
    ctx, inp = ctx_inp(now, games)
    ob = board(OWNER, now, shift, early)
    w = LW.Collector(ctx, inp, ob, prior_ids=LW.prior_ids(d, 2026, 15))
    for b in others(now, shift, early):
        w.add_board(b)
    return ledger.update(ob, d, now=at(now), wide=doc_of(w))


def no_stamps(league):
    out = copy.deepcopy(league)
    for e in out.values():
        for k in ("published_at", "suggested_at"):
            e.pop(k, None)
        (e.get("first") or {}).pop("published_at", None)
    return out


def blob(x):
    return json.dumps(x, sort_keys=True)


def shown_by_others():
    """{free agent id: marks} over the other 11 boards (rostered players filtered)."""
    out = {}
    roster = LW.rostered(ROSTERS)
    for b in others():
        for pid, where in LW.shown_free_agents(b).items():
            if pid not in roster:
                out.setdefault(pid, [])
                out[pid] += [m for m in where if m not in out[pid]]
    return out


@mock.patch("team_weight.ledger_entry", weights_entry)
class CombinedEquivalent(unittest.TestCase):
    """The pre-registered primary, (a) to (c)."""

    @needs_assets(*ASSETS)
    def test_owner_then_others_equals_one_combined_build(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b, \
                tempfile.TemporaryDirectory() as t:
            want = combined(Path(a))
            before = owner_step(Path(b))
            rec = ledger.update_others(others_doc(t), Path(b), now=at(MERGE))
            on_disk = json.loads(ledger.path_for(Path(b), 2026, 15).read_text())
        self.assertEqual(on_disk["league"], rec["league"])
        # (a) every free agent the other boards show, roster "fa", with its shown marks
        for pid, where in shown_by_others().items():
            e = rec["league"].get(pid)
            self.assertIsNotNone(e, pid)
            self.assertEqual(e["roster"], LW.FA)
            for m in where:
                self.assertIn(m, e.get("shown") or [], pid)
        # (b) the same league (timestamps aside), derive and weights as one combined build
        self.assertEqual(no_stamps(rec["league"]), no_stamps(want["league"]))
        self.assertEqual(rec["derive"], want["derive"])
        self.assertEqual(rec["weights"], want["weights"])
        self.assertEqual(len(rec["weights"]), 12)
        self.assertIn("12", rec["derive"]["faab"][-1][1])       # a team only its own board lists
        # (c) the owner's records untouched
        self.assertEqual(blob(rec["players"]), blob(before["players"]))
        self.assertEqual(blob(rec["derive"]["teams"][str(OWNER)]), blob(before["derive"]["teams"][str(OWNER)]))
        self.assertEqual(blob(rec["weights"][str(OWNER)]), blob(before["weights"][str(OWNER)]))
        self.assertEqual(blob(rec["decisions"]), blob(before["decisions"]))
        for pid, e in before["league"].items():
            if e.get("shown"):
                self.assertEqual(rec["league"][pid]["shown"][:len(e["shown"])], e["shown"], pid)   # owner's first
        self.assertEqual(rec["league"]["f1"]["shown"], ["targets", "spikes", "plan"])    # the owner's mark first
        self.assertEqual(rec["league"]["f1"]["plan_boards"], 12)

    @needs_assets(*ASSETS)
    def test_signals_file_untouched_and_merge_is_idempotent(self):
        with tempfile.TemporaryDirectory() as b, tempfile.TemporaryDirectory() as t:
            owner_step(Path(b))
            ledger.update_signals({"season": 2026, "week": 15, "trending": {"f1": 3}}, Path(b), now=at(NOW))
            sig = ledger.signals_path(Path(b), 2026, 15).read_bytes()
            doc = others_doc(t)
            once = ledger.update_others(doc, Path(b), now=at(MERGE))
            twice = ledger.update_others(doc, Path(b), now=at(MERGE))
            self.assertEqual(ledger.signals_path(Path(b), 2026, 15).read_bytes(), sig)
        self.assertEqual(blob(once["league"]), blob(twice["league"]))       # never counted twice
        self.assertEqual(blob(once["derive"]), blob(twice["derive"]))

    @needs_assets(*ASSETS)
    def test_next_owner_build_keeps_the_others_marks_then_the_next_merge_matches(self):
        """The owner's next run rewrites every free agent with the owner's marks only; the other boards' last marks,
        plan counts and K/DEF weeks stand until their next run, which then matches a combined build again."""
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b, \
                tempfile.TemporaryDirectory() as t:
            combined(Path(a))
            want = combined(Path(a), now=LATER, shift=1)
            owner_step(Path(b))
            first = ledger.update_others(others_doc(t), Path(b), now=at(MERGE))
            mid = owner_step(Path(b), now=LATER, shift=1)
            for pid, e in first["league"].items():
                if e.get("shown") and not e.get("frozen"):
                    self.assertEqual(mid["league"][pid]["shown"], e["shown"], pid)
                    self.assertEqual(mid["league"][pid].get("plan_boards"), 12, pid)
            self.assertEqual(mid["league"]["KC"].get("ros_wk"), first["league"]["KC"]["ros_wk"])
            after = ledger.update_others(others_doc(t, made="2026-12-16T16:40:00Z", shift=1), Path(b),
                                         now=at("2026-12-16T16:40:00Z"))
        self.assertEqual(no_stamps(after["league"]), no_stamps(want["league"]))
        self.assertEqual(blob(after["players"]), blob(mid["players"]))


@mock.patch("team_weight.ledger_entry", weights_entry)
class PointInTime(unittest.TestCase):
    """(d): nothing whose kickoff is at or before the merge (or the others' doc) is written; frozen stays frozen."""

    @needs_assets(*ASSETS)
    def test_kicked_off_rows_never_written_and_frozen_stays(self):
        with tempfile.TemporaryDirectory() as b, tempfile.TemporaryDirectory() as t:
            before = owner_step(Path(b), games=GAMES_EARLY, early=True)
            self.assertIn("fe", before["league"])                 # the owner showed him before kickoff
            path = ledger.path_for(Path(b), 2026, 15)
            rec = json.loads(path.read_text())
            rec["league"]["f2"]["frozen"] = True                   # an entry frozen earlier
            path.write_text(json.dumps(rec, indent=1, sort_keys=True))
            frozen = copy.deepcopy(rec["league"]["f2"])
            doc = others_doc(t, games=GAMES_EARLY, early=True, created=NOW)   # boards made before kickoff
            self.assertIn("fe2", doc["rows"])
            after = ledger.update_others(doc, Path(b), now=at(MERGE))
        self.assertNotIn("fe2", after["league"])                  # kickoff 10:20 <= the doc (10:40): never written
        fe = dict(after["league"]["fe"])
        self.assertTrue(fe.pop("frozen"))
        want = dict(before["league"]["fe"])
        want.pop("frozen")
        self.assertEqual(fe, want)                                # the owner's pre-kickoff entry, untouched
        self.assertEqual(after["league"]["f2"], frozen)                              # frozen stays as it was


@mock.patch("team_weight.ledger_entry", weights_entry)
class OwnerKeyed(unittest.TestCase):
    @needs_assets(*ASSETS)
    def test_owner_rows_in_the_others_doc_are_never_written(self):
        """Even a doc carrying the owner's board players (or the owner's derive and weights) leaves them alone."""
        with tempfile.TemporaryDirectory() as b, tempfile.TemporaryDirectory() as t:
            before = owner_step(Path(b))
            doc = others_doc(t)
            pid = f"p{OWNER}a"
            doc["rows"][pid] = dict(doc["rows"]["p1a"], roster=OWNER, plan_n=3, ros_wk={"15": 1.0})
            doc["shown"][pid] = ["targets"]
            doc["derive"]["teams"][str(OWNER)] = {"drops": ["p1a"]}
            doc["weights"][str(OWNER)] = {"mode": "team"}
            rec = ledger.update_others(doc, Path(b), now=at(MERGE))
        self.assertNotIn(pid, rec["league"])
        self.assertNotIn(pid, rec["others"]["rows"])
        self.assertEqual(blob(rec["players"]), blob(before["players"]))
        self.assertEqual(blob(rec["derive"]["teams"][str(OWNER)]), blob(before["derive"]["teams"][str(OWNER)]))
        self.assertEqual(blob(rec["weights"][str(OWNER)]), blob(before["weights"][str(OWNER)]))


class NoRecord(unittest.TestCase):
    def test_no_week_record_writes_nothing_and_warns(self):
        doc = {"season": 2026, "week": 15, "generated_at": MERGE, "rows": {"f1": {"roster": "fa"}}, "boards": 11}
        with tempfile.TemporaryDirectory() as d, mock.patch("builtins.print") as pr:
            self.assertIsNone(ledger.update_others(doc, Path(d), now=at(MERGE)))
            self.assertEqual(list(Path(d).rglob("*")), [])
        self.assertIn("::warning::", pr.call_args[0][0])

    def test_cli_exits_zero_on_broken_or_missing_doc(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "others.json"
            bad.write_text("{broken")
            for p in (bad, Path(d) / "missing.json"):
                with mock.patch.object(sys, "argv", ["ledger.py", "update-others", str(p), str(Path(d) / "L")]), \
                        mock.patch("builtins.print"):
                    ledger.main()                                  # no SystemExit, nothing raised
            self.assertFalse((Path(d) / "L").exists())


class OthersOnlyBuild(unittest.TestCase):
    """build_board --others-only writes data/ledger_wide_others.json with the other boards' free agents."""

    def run_others_only(self, d, fake_build_others, collector=None):
        import build_board as BB
        import league_boards as LB
        ctx, inp = ctx_inp(NOW)
        inp.warnings = []
        patches = [mock.patch.object(BB, "gather", lambda **kw: inp), mock.patch.object(BB, "Ctx", lambda i: ctx),
                   mock.patch.object(LB, "build_others", fake_build_others),
                   mock.patch.object(LB, "teams_index", lambda *a, **k: {"teams": []}),
                   mock.patch.object(LW, "pregame_store", lambda *a: {}),
                   mock.patch.object(sys, "argv", ["build_board.py", "--out", str(d / "board.json"), "--others-only"]),
                   mock.patch("builtins.print")]
        if collector is not None:
            patches.append(mock.patch.object(LW, "Collector", collector))
        for p in patches:
            p.start()
        try:
            try:
                BB.main()
            except SystemExit as e:
                self.assertIn(e.code, (0, None))
        finally:
            for p in reversed(patches):
                p.stop()
        return d / "ledger_wide_others.json"

    @staticmethod
    def fake(*a, on_board=None, **k):
        for b in others():
            if on_board is not None:
                on_board(b["team"]["roster_id"], b)
        return {b["team"]["roster_id"]: {"built": True} for b in others()}

    @needs_assets(*ASSETS)
    @mock.patch("team_weight.ledger_entry", weights_entry)
    def test_others_only_writes_every_free_agent_the_other_boards_show(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            owner_files = {d / "board.json": b'{"owner": 1}', d / "ledger_board.json": b'{"l": 1}',
                           d / "ledger_wide.json": b'{"w": 1}', d / "signals.json": b'{"s": 1}'}
            for f, x in owner_files.items():
                f.write_bytes(x)
            path = self.run_others_only(d, self.fake)
            self.assertTrue(path.exists(), "data/ledger_wide_others.json not written")
            doc = json.loads(path.read_text())
            for f, x in owner_files.items():
                self.assertEqual(f.read_bytes(), x, f.name)
            self.assertFalse((d / "boards" / f"{OWNER}.json").exists())
        self.assertEqual((doc["source"], doc["owner_roster_id"], doc["boards"]), ("others", OWNER, 11))
        for pid, where in shown_by_others().items():
            self.assertIn(pid, doc["rows"], pid)
            self.assertEqual(doc["rows"][pid]["roster"], LW.FA)
            self.assertEqual(doc["shown"][pid], where)
        self.assertNotIn(f"p{OWNER}a", doc["rows"])                # nothing of the owner's board
        self.assertEqual(set(doc["weights"]), {str(r) for r in range(1, 13) if r != OWNER})

    def test_collector_failure_or_write_failure_leaves_no_stale_file(self):
        class Boom:
            def __init__(self, *a, **k):
                raise RuntimeError("collector down")

        class BadDoc:
            boards_n, rows = 1, {}

            def __init__(self, *a, **k):
                pass

            def add_board(self, b):
                raise ValueError("bad board")

            def doc(self):
                raise ValueError("broken doc")

        for collector in (Boom, BadDoc):
            with tempfile.TemporaryDirectory() as d:
                d = Path(d)
                (d / "ledger_wide_others.json").write_text('{"stale": "last run"}')
                path = self.run_others_only(d, self.fake, collector=collector)
                self.assertFalse(path.exists(), collector.__name__)

    def test_gather_failure_still_removes_a_stale_file(self):
        import build_board as BB
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "ledger_wide_others.json").write_text('{"stale": 1}')
            with mock.patch.object(BB, "gather", side_effect=RuntimeError("no data")), \
                    mock.patch.object(sys, "argv", ["build_board.py", "--out", str(d / "board.json"), "--others-only"]), \
                    mock.patch("builtins.print"):
                BB.main()
            self.assertFalse((d / "ledger_wide_others.json").exists())


if __name__ == "__main__":
    unittest.main()


class ShellCtx:
    """model.Ctx as build_board.others_only holds it right after Ctx(inputs): the week's games, no matrix_values
    (model.build_board sets ctx.matrix_values on each board; Ctx.__init__ never does)."""

    def __init__(self, games=GAMES):
        self.cur = SimpleNamespace(games=games)


@mock.patch("team_weight.ledger_entry", weights_entry)
class OthersOrder(unittest.TestCase):
    """Fix round bug 3 (reports/recheck_fixes.md): the second build made its collector before any board set the shared
    values, so every row was skipped ("others' wide ledger rows: 0 players from 11 boards" on main). Built in the
    order others_only calls things, with no private assets."""

    def run_build(self, d):
        import build_board as BB
        import league_boards as LB
        import model
        self.assertFalse(hasattr(model.Ctx, "matrix_values"))     # no class-level values to fall back on
        ctx = ShellCtx()
        _, inp = ctx_inp(NOW)
        inp.warnings = []

        def build_others(inputs, c, *a, on_board=None, **k):
            for b in others():                                    # model.build_board, then league_boards' callback
                c.matrix_values = {}
                c.matrix_values = values()
                on_board(b["team"]["roster_id"], b)
            return {b["team"]["roster_id"]: {"built": True} for b in others()}

        lines = []
        patches = [mock.patch.object(BB, "gather", lambda **kw: inp), mock.patch.object(BB, "Ctx", lambda i: ctx),
                   mock.patch.object(LB, "build_others", build_others),
                   mock.patch.object(LB, "teams_index", lambda *a, **k: {"teams": []}),
                   mock.patch.object(LW, "pregame_store", lambda *a: {}),
                   mock.patch.object(sys, "argv", ["build_board.py", "--out", str(d / "board.json"), "--others-only"]),
                   mock.patch("builtins.print", lambda *a, **k: lines.append(" ".join(map(str, a))))]
        for p in patches:
            p.start()
        try:
            try:
                BB.main()
            except SystemExit as e:
                self.assertIn(e.code, (0, None))
        finally:
            for p in reversed(patches):
                p.stop()
        path = d / LW.LEDGER_WIDE_OTHERS
        self.assertTrue(path.exists(), lines)
        return json.loads(path.read_text()), lines

    @staticmethod
    def week_record(d):
        """The owner's step's record, written by hand (no private assets): the owner's two players, one of them
        (p11a) also a league entry of the owner's latest build, as a pickup made mid-week would leave it."""
        rec = {"season": 2026, "week": 15, "owner_roster_id": OWNER, "last_build": NOW,
               "players": {f"p{OWNER}a": {"roster": OWNER}, f"p{OWNER}b": {"roster": OWNER}},
               "league": {f"p{OWNER}a": {"published_at": NOW, "roster": OWNER, "kickoff_utc": SUN,
                                         "suggested": "start", "slot": "WR"}}}
        path = ledger.path_for(d, 2026, 15)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(rec))
        return rec

    def test_second_build_records_the_other_boards_free_agents(self):
        with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as L:
            doc, lines = self.run_build(Path(t))
            only_others = set(shown_by_others()) - set(LW.shown_free_agents(board(OWNER)))
            self.assertTrue(only_others)
            got = only_others & set(doc["rows"])
            self.assertTrue(got, f"no row for a free agent only the other boards show: {lines}")
            for pid in got:
                self.assertEqual(doc["rows"][pid]["roster"], LW.FA)
            self.assertIn(f"others' wide ledger rows: {len(doc['rows'])} players from 11 boards", lines)
            self.assertGreater(len(doc["rows"]), 0)
            self.week_record(Path(L))
            rec = ledger.update_others(doc, Path(L), now=at(MERGE))
        for pid in got:
            self.assertEqual(rec["league"][pid]["roster"], LW.FA, pid)
            self.assertEqual(rec["league"][pid]["published_at"], doc["generated_at"])

    def test_owner_guards_each_hold_alone(self):
        """The owner-id guard on the start/sit loop and on the fresh rows are each needed on their own (batch B
        item 4: removing either alone failed no test)."""
        pid = f"p{OWNER}a"
        with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as L:
            doc, _ = self.run_build(Path(t))
            doc["rows"][pid] = dict(doc["rows"]["p1a"], roster=OWNER, suggested="bench", slot="BN")
            doc["rows"][f"p{OWNER}b"] = dict(doc["rows"]["p1b"], roster=OWNER)
            before = self.week_record(Path(L))
            handed = []
            real = ledger.update_league
            with mock.patch.object(ledger, "update_league",
                                   lambda rec, wide, *a: (handed.extend(wide.get("rows") or {}), real(rec, wide, *a))):
                rec = ledger.update_others(doc, Path(L), now=at(MERGE))
        self.assertEqual(rec["league"][pid], before["league"][pid])      # start/sit loop: the owner's call stays
        self.assertNotIn(f"p{OWNER}b", handed)                           # fresh rows: owner ids never handed on
        self.assertNotIn(pid, handed)
        self.assertEqual(rec["players"], before["players"])
