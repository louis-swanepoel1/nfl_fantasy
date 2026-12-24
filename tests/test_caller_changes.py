"""Offline tests for the New play caller alert (scripts/caller_changes.py; display only).

Owner, 14 Dec 2026: "the scheme is different. It's not the same offense anymore ... that should be like a trigger
to say, okay, something has changed" (chosen: "Alert + dated record"). reports/research_coach_change.md,
reports/caller_changes_build.md. Synthetic lists and teams only; no network, standard library only.

    python -m unittest tests.test_caller_changes -v
"""
import copy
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

import caller_changes as CC  # noqa: E402

S = 2026


def lst(calls: dict, team="AAA", season=S, hc=None, fetched="2026-12-14T04:10:00Z"):
    """calls: {week: off play caller}; hc: {week: head coach} (default "Coach")."""
    rows = [{"season": str(season), "week": str(w), "team": team, "game_id": f"{season}_{w:02d}_{team}_ZZZ",
             "off_play_caller": c, "def_play_caller": "Dee", "head_coach": (hc or {}).get(w, "Coach")}
            for w, c in sorted(calls.items())]
    return {"rows": rows, "fetched_at": fetched, "source_updated_at": None}


def sched(played_to: int, weeks=range(1, 19), team="AAA", season=S, bye=None):
    out = []
    for w in weeks:
        if w == bye:
            continue
        done = w <= played_to
        out.append({"season": str(season), "game_type": "REG", "week": str(w), "home_team": team, "away_team": "ZZZ",
                    "home_score": "20" if done else "", "away_score": "17" if done else ""})
    return out


def pw(week, pid, name, pos, targets, team="AAA"):
    return {"player_id": pid, "player_display_name": name, "position": pos, "season": str(S), "week": str(week),
            "season_type": "REG", "team": team, "targets": str(targets)}


def state(calls, played_to, week, kind="opc", hc=None):
    return CC.team_state(CC.season_list(lst(calls, hc=hc)["rows"], S)["AAA"], CC.games(sched(played_to), S)["AAA"],
                         week, kind)


class TeamState(unittest.TestCase):
    def test_no_change_is_silent(self):
        self.assertIsNone(state({w: "Old" for w in range(1, 19)}, 13, 14))

    def test_change_with_one_game_under_the_new_caller(self):
        calls = {w: "Old" for w in range(1, 14)} | {w: "New" for w in range(14, 19)}
        st = state(calls, 14, 15)
        self.assertEqual((st["old"], st["new"], st["games"], st["first_week"], st["coming_week"]),
                         ("Old", "New", 1, 14, 15))
        self.assertEqual(st["weeks_post"], [14])
        self.assertEqual(st["weeks_pre"], list(range(1, 14)))

    def test_announced_before_his_first_game(self):
        """The list names the new caller for the coming game: the alert shows, with no game under him yet."""
        calls = {w: "Old" for w in range(1, 14)} | {w: "New" for w in range(14, 19)}
        st = state(calls, 13, 14)
        self.assertEqual((st["new"], st["games"], st["weeks_post"]), ("New", 0, []))

    def test_list_silent(self):
        """The list still names the old caller for the coming game (it lagged the 2026 change by days), or has no
        row for it: nothing is said, whatever the later weeks hold."""
        calls = {w: "Old" for w in range(1, 16)} | {w: "New" for w in range(16, 19)}
        self.assertIsNone(state(calls, 13, 14))
        calls = {w: "Old" for w in range(1, 14)}
        self.assertIsNone(state(calls, 13, 14))

    def test_never_reads_an_unplayed_or_later_game(self):
        """Weeks 14-15 are listed under the new caller but unplayed: none counts as a game under him, and week 16+
        records never decide anything."""
        calls = {w: "Old" for w in range(1, 14)} | {w: "New" for w in range(14, 19)}
        st = state(calls, 13, 14)
        self.assertEqual(st["games"], 0)
        st = state(calls, 13, 15)     # Week 14 has no score yet: it is never a game under him
        self.assertEqual((st["coming_week"], st["games"], st["weeks_pre"]), (15, 0, list(range(1, 14))))
        calls = {w: "Old" for w in range(1, 15)} | {w: "New" for w in range(15, 19)}
        self.assertIsNone(state(calls, 13, 14))

    def test_fill_in_ends_when_the_old_caller_is_back(self):
        calls = {w: "Old" for w in range(1, 19)}
        calls[12] = "Sub"
        self.assertEqual(state(calls, 11, 12)["new"], "Sub")       # while he fills in
        self.assertEqual(state(calls, 12, 13), None)                 # the old caller is back for the coming game
        self.assertEqual(state(calls, 13, 14), None)

    def test_ends_after_five_games(self):
        calls = {w: "Old" for w in range(1, 6)} | {w: "New" for w in range(6, 19)}
        self.assertEqual(state(calls, 10, 11)["games"], 5)
        self.assertIsNone(state(calls, 11, 12))

    def test_a_change_before_the_season_is_not_one(self):
        self.assertIsNone(state({w: "New" for w in range(1, 19)}, 13, 14))

    def test_head_coach_change(self):
        calls = {w: "Same" for w in range(1, 19)}
        hc = {w: ("Fired" if w < 10 else "Interim") for w in range(1, 19)}
        self.assertIsNone(state(calls, 11, 12, "opc", hc=hc))
        st = state(calls, 11, 12, "hc", hc=hc)
        self.assertEqual((st["old"], st["new"], st["games"]), ("Fired", "Interim", 2))

    def test_names_compare_loosely(self):
        calls = {w: "Shane Day" for w in range(1, 10)} | {w: "shane  day." for w in range(10, 19)}
        self.assertIsNone(state(calls, 11, 12))


class Rows(unittest.TestCase):
    CALLS = {w: "Mike Old" for w in range(1, 14)} | {w: "Shane New" for w in range(14, 19)}

    def stats(self):
        rows = []
        for w in range(1, 15):
            rows.append(pw(w, "J", "Jay Wide", "WR", 4 if w < 14 else 8))
            rows.append(pw(w, "M", "Em Slot", "WR", 5 if w < 14 else 7))
            rows.append(pw(w, "T", "Tee End", "TE", 3))
            if w < 14:
                rows.append(pw(w, "H", "Harris Out", "WR", 6))           # a regular, absent in Week 14
            rows.append(pw(w, "Q", "Quinn Back", "QB", 0))
        rows.append(pw(15, "J", "Jay Wide", "WR", 30))                     # a later (unplayed) week: never read
        rows.append(pw(14, "Z", "Other Team", "WR", 9, team="ZZZ"))
        return rows

    def league(self, played_to=14, week=15, snaps=None, rostered=("M",)):
        sp = {"sJ": {"team": "AAA"}, "sM": {"team": "AAA"}, "sT": {"team": "ZZZ"}, "sH": {"team": "AAA"}}
        return CC.league_rows(lst(self.CALLS), sched(played_to), self.stats(), S, week, snaps=snaps,
                              sleeper_ids={"J": "sJ", "M": "sM", "T": "sT", "H": "sH"}, sleeper_players=sp,
                              rostered={"s" + r for r in rostered})

    def test_row_shares_and_teammate_out(self):
        r, = self.league()
        self.assertEqual((r["team"], r["role"], r["old"], r["new"], r["games"]), ("AAA", "play caller", "Mike Old", "Shane New", 1))
        sh = {x["name"]: x for x in r["shares"]}
        self.assertAlmostEqual(sh["Jay Wide"]["before"], 4 / 18, places=3)
        self.assertAlmostEqual(sh["Jay Wide"]["after"], 8 / 18, places=3)     # week 15's 30 targets never counted
        self.assertEqual(sh["Harris Out"]["after"], 0.0)
        self.assertNotIn("Quinn Back", sh)
        self.assertEqual([m["name"] for m in r["teammate_out"]], ["Harris Out"])
        self.assertEqual(r["teammate_out_text"], ["Harris Out (33% of targets before) missed Week 14"])
        self.assertEqual(r["fetched_at"], "2026-12-14T04:10:00Z")
        self.assertEqual(r["history"], CC.HISTORY)
        self.assertIn("26 changes since 2020", r["history"])
        # Plain, never a boost (review, 15 Dec 2026; reports/research_coach_change.md: no change on average)
        import model
        self.assertLessEqual(len(r["history"]), model.SAY_MAX)
        self.assertIn("didn't move on average", r["history"])
        self.assertNotIn("more points", r["history"])
        self.assertEqual(r["note"], "New play caller (Shane New, 1 game): roles can shift.")
        # Free agents: on the share table, on no roster and still on the team (Tee End moved on, Em Slot is rostered).
        self.assertEqual({x["player_id"] for x in r["free_agents"]}, {"sJ", "sH"})

    def test_snaps_say_he_played(self):
        r, = self.league(snaps=[{"game_type": "REG", "week": "14", "player": "Harris Out", "team": "AAA", "offense_pct": "0.4"}])
        self.assertEqual(r["teammate_out"], [])

    def test_no_shares_before_a_game_is_played(self):
        r, = self.league(played_to=13, week=14)
        self.assertEqual((r["games"], r["shares"], r["teammate_out"]), (0, [], []))
        self.assertIn("first game this week", r["note"])

    def test_silent_list_and_no_list(self):
        self.assertEqual(CC.league_rows(None, sched(14), [], S, 15), [])
        self.assertEqual(CC.league_rows({"rows": []}, sched(14), [], S, 15), [])
        silent = lst({w: "Mike Old" for w in range(1, 19)})
        self.assertEqual(CC.league_rows(silent, sched(14), self.stats(), S, 15), [])

    def test_board_rows_name_my_players_and_drop_them_from_free_agents(self):
        mine = [{"id": "sJ", "name": "Jay Wide", "pos": "WR", "team": "AAA"},
                {"id": "k", "name": "Kick", "pos": "K", "team": "AAA"},
                {"id": "o", "name": "Elsewhere", "pos": "WR", "team": "BBB"}]
        r, = CC.rows(self.league(), mine)
        self.assertEqual([m["player_id"] for m in r["mine"]], ["sJ"])
        self.assertEqual({x["player_id"] for x in r["free_agents"]}, {"sH"})
        r2, = CC.rows(self.league(), [])
        self.assertEqual(r2["mine"], [])

    def test_annotate_is_a_note_not_a_trigger(self):
        r = CC.rows(self.league(), [])
        players = [{"id": "a", "pos": "WR", "team": "AAA"}, {"id": "b", "pos": "WR", "team": "BBB"},
                   {"id": "c", "pos": "K", "team": "AAA"}, {"id": "d", "pos": "TE", "team": "AAA", "done": True}]
        spikes = [{"player_id": "e", "pos": "WR", "team": "AAA", "reasons": ["Snaps up"], "codes": ["snap"], "rate": 0.4}]
        before = copy.deepcopy(spikes)
        n = CC.annotate(players, spikes, r, played=lambda p: p.get("done"))
        self.assertEqual(n, 2)
        self.assertEqual(players[0]["caller_note"], r[0]["note"])
        self.assertNotIn("caller_note", players[1])
        self.assertNotIn("caller_note", players[2])
        self.assertNotIn("caller_note", players[3])          # his game has kicked off: the row shows only his points
        self.assertEqual(spikes[0]["caller_note"], r[0]["note"])
        self.assertEqual({k: v for k, v in spikes[0].items() if k != "caller_note"}, before[0])   # no reason, rate or code


class Record(unittest.TestCase):
    def test_record_is_compact_and_this_season_only(self):
        rows = lst({1: "A", 2: "B"})["rows"] + lst({1: "Old"}, season=2025)["rows"]
        rec = CC.record({"rows": rows, "fetched_at": "2026-12-14T04:10:00Z"}, S)
        self.assertEqual(rec["rows"], [[1, "AAA", "A", "Dee", "Coach"], [2, "AAA", "B", "Dee", "Coach"]])
        self.assertEqual((rec["fetched_at"], rec["season"]), ("2026-12-14T04:10:00Z", S))
        self.assertIsNone(CC.record(None, S))

    def test_ledger_keeps_a_dated_copy_when_the_rows_change(self):
        import ledger
        from datetime import datetime, timezone
        at = lambda s: datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)  # noqa: E731
        a = CC.record(lst({1: "A", 2: "A"}, fetched="2026-12-08T04:10:00Z"), S)
        b = CC.record(lst({1: "A", 2: "B"}, fetched="2026-12-14T04:10:00Z"), S)
        with tempfile.TemporaryDirectory() as d:
            ledger.update_signals({"season": S, "week": 14, "callers": a}, Path(d), now=at("2026-12-08T04:12:00Z"))
            ledger.update_signals({"season": S, "week": 14, "callers": dict(a, fetched_at="2026-12-09T04:10:00Z")}, Path(d),
                                  now=at("2026-12-09T04:12:00Z"))
            rec = ledger.update_signals({"season": S, "week": 14, "callers": b}, Path(d), now=at("2026-12-14T04:12:00Z"))
            self.assertEqual(len(rec["callers"]), 2)
            self.assertEqual((rec["callers"][0]["first_seen"], rec["callers"][0]["last_fetched_at"]),
                             ("2026-12-08T04:12:00Z", "2026-12-09T04:10:00Z"))
            self.assertEqual((rec["callers"][1]["first_seen"], rec["callers"][1]["rows"][1][2]), ("2026-12-14T04:12:00Z", "B"))
            on_disk = json.loads(ledger.signals_path(Path(d), S, 14).read_text())
            self.assertEqual(on_disk["callers"], rec["callers"])

    def test_write_signals_keeps_the_copy(self):
        import build_board as BB
        rec = CC.record(lst({1: "A"}), S)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "signals.json"
            BB.write_signals(p, {"season": S, "week": 14}, {"callers": rec})
            self.assertEqual(json.loads(p.read_text())["callers"], rec)


class Fetch(unittest.TestCase):
    CSV = ("season,week,team,game_id,off_play_caller,def_play_caller,head_coach\n"
           "2026,1,AAA,2026_01_AAA_ZZZ,Old,Dee,Coach\n2026,2,AAA,2026_02_AAA_ZZZ,New,Dee,Coach\n")

    def test_own_folder_daily_and_the_blend_copy_untouched(self):
        from sources import Fetcher
        with tempfile.TemporaryDirectory() as d:
            blend = Path(d) / "all_playcallers.csv"
            blend.write_text("the blend's copy\n")
            f = Fetcher(Path(d))
            calls = []

            def fake_get(url, *a, **k):
                calls.append(url)
                return self.CSV.encode(), {}
            with mock.patch("sources._get", fake_get):
                sig, warn = {}, []
                got = CC.gather(f, S, sig, warn)
                CC.gather(f, S, sig, warn)                       # within a day: read from the cache
            self.assertEqual((calls, warn), ([CC.URL], []))
            self.assertEqual(len(got["rows"]), 2)
            self.assertEqual(sig["callers"]["rows"][1], [2, "AAA", "New", "Dee", "Coach"])
            self.assertIn(CC.LABEL, f.refreshed)
            self.assertEqual(blend.read_text(), "the blend's copy\n")
            self.assertTrue((Path(d) / CC.CACHE_SUB / "all_playcallers.csv").exists())
            # A day later it is fetched again.
            old = time.time() - CC.MAX_AGE - 60
            os.utime(Path(d) / CC.CACHE_SUB / "all_playcallers.csv", (old, old))
            with mock.patch("sources._get", fake_get):
                CC.gather(f, S, {}, [])
            self.assertEqual(len(calls), 2)

    def test_a_failure_warns_softly(self):
        from sources import Fetcher

        def boom(*a, **k):
            raise OSError("offline")
        with tempfile.TemporaryDirectory() as d, mock.patch("sources._get", boom):
            sig, warn = {}, []
            self.assertIsNone(CC.gather(Fetcher(Path(d)), S, sig, warn))
        self.assertEqual(sig, {})
        self.assertEqual(len(warn), 1)
        self.assertIn("Play-caller list unavailable", warn[0])

    def test_a_failure_falls_back_to_the_last_copy(self):
        """Review, 15 Dec 2026: a failed daily fetch reads the copy already in .cache/callers_live/ and says so,
        instead of no alert. Deliberate break: without the fallback, gather returns nothing."""
        from sources import Fetcher
        with tempfile.TemporaryDirectory() as d:
            f = Fetcher(Path(d))
            with mock.patch("sources._get", lambda *a, **k: (self.CSV.encode(), {})):
                CC.gather(f, S, {}, [])
            old = time.time() - 3 * CC.MAX_AGE
            os.utime(Path(d) / CC.CACHE_SUB / "all_playcallers.csv", (old, old))

            def boom(*a, **k):
                raise OSError("offline")
            sig, warn = {}, []
            with mock.patch("sources._get", boom):
                got = CC.gather(Fetcher(Path(d)), S, sig, warn)
        self.assertIsNotNone(got)
        self.assertEqual(len(got["rows"]), 2)
        self.assertEqual(got["stale"], "OSError")
        self.assertEqual(sig["callers"]["rows"][1], [2, "AAA", "New", "Dee", "Coach"])
        self.assertEqual(len(warn), 1)
        self.assertIn("today's fetch failed (OSError); using the copy from", warn[0])


class Boards(unittest.TestCase):
    """Through model.build_board on the synthetic league (tests/fixtures.py; Week 5, weeks 1-4 played): CCC's
    head coach changed in Week 4 and BBB's play caller is new for the coming game."""

    @staticmethod
    def callers():
        import fixtures
        rows = []
        for t in fixtures.TEAMS:
            for w in range(1, 18):
                opc = "New Caller" if (t == "BBB" and w >= 5) else f"{t} Caller"
                hc = "Interim Coach" if (t == "CCC" and w >= 4) else f"{t} Coach"
                rows.append({"season": "2026", "week": str(w), "team": t, "game_id": "", "off_play_caller": opc,
                             "def_play_caller": "D", "head_coach": hc})
        return {"rows": rows, "fetched_at": "2026-10-09T04:10:00Z", "source_updated_at": None}

    @staticmethod
    def strip(b):
        b = copy.deepcopy(b)
        b.pop("caller_changes", None)
        for p in b.get("players") or []:
            p.pop("caller_note", None)
        for s in (b.get("waivers") or {}).get("spikes") or []:
            s.pop("caller_note", None)
        return json.dumps(b, sort_keys=True, default=str)

    def test_owner_and_other_team_boards(self):
        import fixtures
        import league_boards as LB
        from model import Ctx, build_board
        inp = fixtures.league_inputs()
        inp.id_map = dict(fixtures.GSIS)
        plain = build_board(copy.deepcopy(inp))
        inp.callers = self.callers()
        base = list(inp.warnings)
        inp.all_teams = True
        ctx = Ctx(inp)
        owner = build_board(inp, ctx)
        # Numbers never change: the board is the same without the list, but for the alert and its notes.
        self.assertEqual(self.strip(owner), self.strip(plain))
        self.assertEqual(plain["caller_changes"], [])
        rows = {r["team"]: r for r in owner["caller_changes"]}
        self.assertEqual(set(rows), {"BBB", "CCC"})
        self.assertEqual((rows["BBB"]["role"], rows["BBB"]["games"]), ("play caller", 0))
        self.assertEqual((rows["CCC"]["role"], rows["CCC"]["old"], rows["CCC"]["new"], rows["CCC"]["games"]),
                         ("head coach", "CCC Coach", "Interim Coach", 1))
        self.assertEqual({m["player_id"] for m in rows["CCC"]["mine"]}, {"7"})
        self.assertEqual({m["player_id"] for m in rows["BBB"]["mine"]}, {"6"})
        self.assertEqual({x["player_id"] for x in rows["BBB"]["free_agents"]}, {"20"})
        by = {p["id"]: p for p in owner["players"]}
        self.assertIn("New head coach (Interim Coach, 1 game)", by["7"]["caller_note"])
        self.assertNotIn("caller_note", by["1"])
        self.assertFalse(any("play caller" in w.lower() for w in owner["warnings"]))
        # Another member's board on the same Ctx: the same league rows, its own players.
        with tempfile.TemporaryDirectory() as d:
            LB.write_board(owner, 1, Path(d) / "boards", Path(d) / "store")
            LB.build_others(inp, ctx, Path(d) / "boards", 1, base, 60.0, store=Path(d) / "store",
                            build=build_board, per_team=60.0, log=lambda *_: None)
            other = json.loads((Path(d) / "boards" / "2.json").read_text())
        orows = {r["team"]: r for r in other["caller_changes"]}
        self.assertEqual(set(orows), {"BBB", "CCC"})
        self.assertEqual({m["player_id"] for m in orows["CCC"]["mine"]}, {"21", "23"})
        self.assertEqual(orows["BBB"]["mine"], [])
        oby = {p["id"]: p for p in other["players"]}
        self.assertIn("caller_note", oby["21"])
        self.assertTrue(oby["23"]["caller_note"].endswith("roles can shift."), oby["23"]["caller_note"])
        self.assertNotIn("Our number still counts the earlier games", oby["23"]["caller_note"])

    def test_a_broken_list_warns_and_the_board_stands(self):
        import fixtures
        from model import build_board
        inp = fixtures.inputs()
        inp.callers = {"rows": [{"season": "2026", "week": "x"}], "fetched_at": None}
        b = build_board(inp)
        self.assertEqual(b["caller_changes"], [])
        inp.callers = {"rows": "not a list of rows"}
        b = build_board(inp)
        self.assertEqual(b["caller_changes"], [])
        self.assertTrue(any("New play caller alert unavailable" in w for w in b["warnings"]))


if __name__ == "__main__":
    unittest.main()
