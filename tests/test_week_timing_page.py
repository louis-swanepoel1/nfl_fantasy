"""The page is right for the time of week (week timing audit J8/J9): the timing fixture (tests/timing_fixture.py) read
at six moments with a fake page clock (tests/smoke_timing.mjs holds each defect class), and each rule broken on
purpose fails.   python -m unittest tests.test_week_timing_page

Skips when Node or Playwright is missing, unless REQUIRE_BROWSER=1.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import timing_fixture as TF  # noqa: E402
from smoke_split import on_purpose  # noqa: E402  (deliberate-break tests: off the deploy path)


def _browser_ready() -> bool:
    if not shutil.which("node"):
        return False
    return subprocess.run(["node", "-e", "require('playwright')"], cwd=ROOT, capture_output=True).returncode == 0


def run_timing(board: dict, moments: list, page=None, shots: str | None = None, label: str = "timing"):
    """The smoke test's own result. page: a function that breaks index.html on purpose."""
    with tempfile.TemporaryDirectory() as site:
        html = (ROOT / "index.html").read_text()
        if page:
            broken = page(html)
            assert broken != html, "the deliberate break changed nothing"
            html = broken
        (Path(site) / "index.html").write_text(html)
        (Path(site) / "data").mkdir()
        (Path(site) / "data" / "board.json").write_text(json.dumps(board))
        T = {"moments": moments, **({"shots": shots} if shots else {})}
        return subprocess.run(["node", str(ROOT / "tests" / "smoke.mjs"), site, label, json.dumps({"timing": T})],
                              cwd=ROOT, capture_output=True, text=True, timeout=300)


class WeekTiming(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not _browser_ready():
            if os.environ.get("REQUIRE_BROWSER") == "1":
                raise RuntimeError("Node + Playwright are required for the page smoke test")
            raise unittest.SkipTest("Node + Playwright not installed")
        cls.pre = TF.board("pre")
        cls.live = TF.board("live")
        cls.after_build = [m for m in TF.MOMENTS if m["now"] >= cls.live["generated_at"]]

    def ok(self, board, moments, **kw):
        out = run_timing(board, moments, **kw)
        self.assertEqual(out.returncode, 0, out.stderr or out.stdout)

    def test_a_board_built_before_the_games_is_right_at_every_moment(self):
        shots = os.environ.get("TIMING_SHOTS")
        self.ok(self.pre, TF.MOMENTS, shots=shots)

    def test_a_board_built_mid_slate_is_right_after_it(self):
        self.ok(self.live, self.after_build)

    def test_a_board_built_mid_game_read_after_the_game(self):
        """Stale final (owner, 25 Dec 2026: built mid PHI-HOU, Smith's 1.9 shown as "Final", real 7.4). The late row the
        build saw live reads "As of <build time>" once its game is over by the clock, never "Final"; the early rows the
        build saw final read "Final"; Wrap's "so far" counts only those as done."""
        self.ok(TF.board("midgame"), TF.MIDGAME_MOMENTS)

    def test_an_unconfirmed_long_game_never_reads_final(self):
        """Confirmed final (owner, 25 Dec 2026) and its follow-up R3 (issue 7): built at kickoff + 4 h 08 while
        Sleeper's feed still calls BBB's game not complete, its rows stay "live" and board.clock.unconfirmed names
        BBB. From 4 h 20 to 6 h 59 nothing on the page calls it over (F3: 0 "over too early"): "Live" on This week
        and in the Wrap's "so far", Start/Sit on this week's game with "Game on". At 7 h 00 the clock rules: "As of
        <build time>", never "Final", and Start/Sit moves to his next game."""
        b = TF.board("unconfirmed")
        self.assertEqual(b["clock"]["unconfirmed"], ["BBB"])
        self.assertTrue(all(p.get("game_state") == "live" for p in b["players"] if p.get("team") == "BBB"))
        self.assertTrue(any(r.get("lk") and r.get("t") == "BBB" for r in b["start_sit"]["rows"]))
        self.ok(b, TF.UNCONFIRMED_MOMENTS)

    def test_an_older_board_without_the_unconfirmed_list_reads_as_before(self):
        """R3: a board from before the confirmed-final fields (no confirm_wait_h, no clock.unconfirmed) keeps the
        page's 4 h clock: at 4 h 20 BBB's row says "As of <build time>" and Start/Sit is on his next game."""
        b = TF.board("unconfirmed_old")
        self.assertNotIn("unconfirmed", b["clock"])
        self.ok(b, TF.UNCONFIRMED_MOMENTS[:1])

    # Each rule broken on purpose fails the timing flow. (page, board, the moments it shows in, a word of the failure.)
    BREAKS = {
        "live chip by the build's word only": ("pre", "stale",
            lambda h: h.replace('x.game_state === "final" ? "final" : gameState(x) === "final" ? "asof" : "live"',
                                'x.game_state === "final" ? "final" : "live"'), "Live"),
        # Stale final (owner, 25 Dec 2026): the label on a score reads the clock again, so a score the build saw live
        # is called "Final" once the clock says the game is over (This week's chip, Start/Sit) ...
        "final label reads the clock again": ("midgame", "m7",
            lambda h: h.replace('x.game_state === "final" ? "final" : gameState(x) === "final" ? "asof"',
                                'x.game_state === "final" || gameState(x) === "final" ? "final" : gameState(x) === "final" ? "asof"'), "stale Final"),
        # ... and finalP alone (Wrap's "so far" table: its chips and the starters it counts as done).
        "finalP reads the clock again": ("midgame", "m7",
            lambda h: h.replace('const finalP = p => scoreState(p) === "final";',
                                'const finalP = p => !!p && (p.game_state === "final" || gameState(p) === "final");'), "stale Final"),
        "a projection stands in for a score": ("pre", "stale",
            lambda h: h.replace('if (playedP(p)) return `<span class="v"><b>–</b></span>`;',
                                'if (playedP(p)) return `<span class="v"><b>${n1(v)}</b></span>`;'), "dash"),
        "a suggestion hidden for the players it names": ("pre", "stale",
            lambda h: h.replace("  const fresh = x => {\n", "  const fresh = x => {\n    if ((x.players || []).some(id => playedP((b.players || []).find(p => String(p.id) === String(id))))) return null;\n"),
            "never expires"),
        "an expired suggestion still shown": ("pre", "stale",
            lambda h: h.replace("at > nowMs() || at <= BUILT) return x;", "true) return x;"), "expired"),
        "the hero forecasts a finished matchup": ("pre", "stale",
            lambda h: h.replace('  if (nowS === "over" || nowS === "settled") {', '  if (false) {'), "forecast"),
        "last week's wrap line over a week under way": ("pre", "stale",
            lambda h: h.replace('!(view === "wrap" && wrapLiveNow && WRAP_PAST.has(x.kind)) && ', ""), "under way"),
        "a K/DEF row names a played game": ("pre", "stale",
            lambda h: h.replace('const oppTxt = (c, shared) => oppPlayed(c) ? "" : c.opp', 'const oppTxt = (c, shared) => c.opp'), "a game already played"),
        "a K/DEF row's QB from a played game": ("pre", "stale",
            lambda h: h.replace("c.def_card.components && !oppPlayed(c) &&", "c.def_card.components &&"), "the QB of a game already played"),
        "a K/DEF row for next week without its week": ("pre", "stale",
            lambda h: h.replace('(oppLater(c) && oppWk(c) !== shared ? ` · Wk ${esc(oppWk(c))}` : "")', '""'), "doesn't say so"),
        "'this wk' after the game on a drop": ("pre", "stale",
            lambda h: h.replace("${hasPlayed(d, d.player_id) ?", "${false ?"), "this wk"),
        "'Wk' number in Yours after his game": ("pre", "stale",
            lambda h: h.replace("const mwk = !k.mine ? \"\" : mp ?", "const mwk = !k.mine ? \"\" : false ?"), "Yours"),
        "a hold outlives its game": ("pre", "stale",
            lambda h: h.replace("const heldNow = (w.held || []).filter(h => !(h.ends_utc && Date.parse(h.ends_utc) <= nowMs()));", "const heldNow = w.held || [];"), "still shows"),
        "a gamble's This week tile after his game": ("pre", "stale",
            lambda h: h.replace("const played = hasPlayed(x, x.player_id), fw =", "const played = false, fw ="), "tile"),
        "a later bye without its week": ("pre", "stale",
            lambda h: h.replace(': "bye" + (oppLater(c) ?', ': "bye" + (false ?'), "bye"),
        "every K/DEF row repeats the week they share": ("live", "live",
            lambda h: h.replace("oppLater(c) && oppWk(c) !== shared ?", "oppLater(c) ?"), "repeats"),
        "the shared week is said nowhere": ("live", "live",
            lambda h: h.replace("<h3>Rest of season${pivWk ? ` · from Wk ${esc(pivWk)}` : \"\"}</h3>", "<h3>Rest of season</h3>"), "doesn't say so"),
        "a drop row with two week labels": ("live", "live",
            lambda h: h.replace("(fromWk(d) && !isNum(d.cost_wk) ?", "(fromWk(d) ?"), "two week labels"),
        "a played row keeps pre-game context": ("live", "live",
            lambda h: h.replace('${done ? "" : adjLine(p) + qbMatchup(p.qb_matchup) + defCard(p.def_card)}', "${adjLine(p)}${qbMatchup(p.qb_matchup)}${defCard(p.def_card)}"), "pre-game context"),
    }

    # Final follow-up R3: the page's clock ignores board.clock.unconfirmed, so a game the build saw unconfirmed is
    # called over at kickoff + 4 h ("As of" on his row, Start/Sit on his next game).
    BREAKS["the page ignores clock.unconfirmed"] = ("unconfirmed", "m8",
        lambda h: h.replace("CLOCK.unconf = new Set(Array.isArray(c.unconfirmed) ? c.unconfirmed.map(String) : []);",
                            "CLOCK.unconf = new Set();"), "over too early")

    def test_the_hero_reads_the_published_matchup_state(self):
        """Review L1: built after the opponent's early game kicked off (none of mine), with the matchup suggestion
        cut by the 3-item cap, the hero follows board.matchup.matchup_state ("live"), not a guess from my rows."""
        b = json.loads(json.dumps(self.pre))
        b["generated_at"] = b["clock"]["built"] = "2026-10-11T14:00:00Z"
        b["matchup"]["matchup_state"] = "live"
        b["suggestions"]["week"] = [x for x in b["suggestions"].get("week") or [] if x.get("kind") != "matchup"]
        moment = [{"name": "l1_opponent_played", "now": "2026-10-11T14:00:00Z", "hero": ["Live"], "noHero": ["Favoured", "Underdog"]}]
        self.ok(b, moment)
        out = run_timing(b, moment, page=lambda h: h.replace("const built = m.matchup_state || ", "const built = "))
        self.assertNotEqual(out.returncode, 0, "the hero guessed and the test didn't notice")

    def test_a_held_last_game_keeps_the_matchup_unsettled(self):
        """Review B2 (final follow-up R3): with the unconfirmed game the last one on both line-ups, the hero doesn't
        call the matchup settled at 4 h 20; it does at 7 h 00. settledAt back on its own 4 h test fails."""
        said = "Every starter on both sides has played"
        b = TF.board("unconfirmed")
        b["matchup"]["my_starters"] = [{"id": "m1", "pos": "QB", "team": "AAA"}, {"id": "m2", "pos": "WR", "team": "BBB"}]
        b["matchup"]["opponent_starters"] = [{"id": "o1", "pos": "QB", "team": "EEE"}, {"id": "o2", "pos": "WR", "team": "AAA"}]
        moments = [{**TF.UNCONFIRMED_HELD[0], "name": "b2_held_not_settled", "noHero": [said]},
                   {"name": "b2_7h00_settled", "now": TF.UNCONFIRMED_MOMENTS[len(TF.UNCONFIRMED_HELD)]["now"], "hero": [said]}]
        self.ok(b, moments)
        out = run_timing(b, moments, page=lambda h: h.replace(
            'if (stateAt(ko, t, r.team) !== "final") return false;', 'if (stateAt(ko, t) !== "final") return false;'))
        self.assertNotEqual(out.returncode, 0, "settled before the wait ran out, and the test didn't notice")
        self.assertIn("b2_held_not_settled", out.stderr + out.stdout)

    def test_a_game_the_build_saw_final_is_final_on_a_slow_clock(self):
        """Review B4 (final follow-up R3): a game the build saw final is final even when the viewer's clock is
        behind the build's (read at kickoff + 3 h 30 on a board built at + 4 h 10): Start/Sit is on his next game.
        Dropping gameState's "the build saw it final" line fails."""
        b = TF.board("midgame")
        n = 0
        for r in b["start_sit"]["rows"]:
            p = next((x for x in b["players"] if str(x["id"]) == str(r["id"])), None)
            if r.get("t") == "AAA" and p and p.get("game_state") == "final":
                r.update(lk=1, gs="final", pts=p.get("actual_pts"), v=round(p.get("exp_pts") or 9.0, 1), x=0, pp=1,
                         nx={"v": 8.8, "h": 8.8, "pp": 1, "r": [2.0, 8.0, 16.0]})
                r.pop("why", None)
                n += 1
        self.assertGreater(n, 0)
        moments = [{"name": "b4_viewer_clock_behind", "now": "2026-10-11T20:30:00Z"}] + TF.MIDGAME_MOMENTS[:1]
        self.assertLess(moments[0]["now"], b["generated_at"])
        self.ok(b, moments)
        out = run_timing(b, moments, page=lambda h: h.replace('  if (x.game_state === "final") return "final";\n', ""))
        self.assertNotEqual(out.returncode, 0, "the build's final was ignored, and the test didn't notice")
        self.assertIn("Start/Sit keeps it as the matchup", out.stderr + out.stdout)

    @on_purpose
    def test_each_rule_broken_on_purpose_fails(self):
        # The "live" board's played rows carry pre-game context only when the page prints it; give them some.
        live = json.loads(json.dumps(self.live))
        for p in live["players"]:
            if p.get("locked"):
                p["qb_matchup"] = {"opp": "XXX", "opp_factor": {}, "def_out": [{"name": "Cordale Flott", "pos": "CB", "status": "Out"}]}
        midgame, unconfirmed = TF.board("midgame"), TF.board("unconfirmed")
        for name, (which, _, brk, word) in self.BREAKS.items():
            with self.subTest(name):
                board = {"live": live, "midgame": midgame, "unconfirmed": unconfirmed}.get(which, self.pre)
                moments = {"live": self.after_build, "midgame": TF.MIDGAME_MOMENTS, "unconfirmed": TF.UNCONFIRMED_HELD}.get(which, TF.MOMENTS)
                out = run_timing(board, moments, page=brk)
                self.assertNotEqual(out.returncode, 0, f"{name}: the break was not caught")
                self.assertIn(word, out.stderr + out.stdout, f"{name}: failed, but not on its rule")


if __name__ == "__main__":
    unittest.main()
