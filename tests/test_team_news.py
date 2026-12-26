"""Offline tests for team news reaching the board on the next build: team-news build
windows (CI gate and crons), Sleeper's live statuses, QB changes and the league-wide alert.

Synthetic data only, no network.
    python -m unittest tests.test_team_news -v
"""
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import ci_gate  # noqa: E402
import qb_changes as QC  # noqa: E402
import qb_context as Q  # noqa: E402
import spikes  # noqa: E402
import wrap  # noqa: E402
from sources import Fetcher  # noqa: E402

UTC = timezone.utc


# ---------------------------------------------------------------------------
# Crons and the gate
# ---------------------------------------------------------------------------
def _crons(final: bool | None = False) -> list[str]:
    """The workflow's crons; final=False leaves out the final-whistle crons (marked "# final whistle"),
    True keeps only them, None keeps all."""
    text = (ROOT / ".github" / "workflows" / "board.yml").read_text()
    rows = re.findall(r'^\s*- cron: "([^"]+)"(.*)$', text, re.M)
    return [c for c, rest in rows if final is None or ("final whistle" in rest) == final]


def _field(f: str, lo: int, hi: int) -> set[int]:
    out = set()
    for part in f.split(","):
        rng, step = (part.split("/") + ["1"])[:2]
        if rng == "*":
            a, b = lo, hi
        elif "-" in rng:
            a, b = map(int, rng.split("-"))
        else:
            a = b = int(rng)
        out |= set(range(a, b + 1, int(step)))
    return out


def _fires(cron: str, t: datetime) -> bool:
    mi, h, dom, mon, dow = cron.split()
    cron_dow = (t.weekday() + 1) % 7   # cron: 0 = Sunday
    day_ok = ((dom == "*" or t.day in _field(dom, 1, 31)) and (dow == "*" or cron_dow in _field(dow, 0, 6)))
    return (t.minute in _field(mi, 0, 59) and t.hour in _field(h, 0, 23) and day_ok
            and (mon == "*" or t.month in _field(mon, 1, 12)))


def _times(start: datetime, end: datetime, window_only: bool | None = None) -> list[datetime]:
    cr = [c for c in _crons() if window_only is None or (not c.startswith("10 ")) == window_only]
    out, t = [], start
    while t < end:
        if any(_fires(c, t) for c in cr):
            out.append(t)
        t += timedelta(minutes=1)
    return out


# 2026 kickoffs (UTC; US daylight time over): a normal week and the special ones.
KICKOFFS = [
    datetime(2026, 12, 4, 1, 15, tzinfo=UTC),    # Thursday night
    datetime(2026, 12, 6, 18, 0, tzinfo=UTC),    # Sunday early
    datetime(2026, 12, 6, 21, 5, tzinfo=UTC),    # Sunday late
    datetime(2026, 12, 6, 21, 25, tzinfo=UTC),
    datetime(2026, 12, 7, 1, 20, tzinfo=UTC),    # Sunday night
    datetime(2026, 12, 8, 1, 15, tzinfo=UTC),    # Monday night
    datetime(2026, 12, 19, 22, 0, tzinfo=UTC),   # Saturday, Week 15
    datetime(2026, 12, 20, 1, 20, tzinfo=UTC),
    datetime(2026, 12, 25, 18, 0, tzinfo=UTC),   # Christmas Day, Week 16
    datetime(2026, 12, 25, 21, 30, tzinfo=UTC),
    datetime(2026, 12, 26, 1, 15, tzinfo=UTC),
]
# US daylight time (ET + 4h): the same weekly slots an hour earlier in UTC (2026 Weeks 2 and
# 5, and Thursday night before daylight time ends on 7 Nov 2027).
KICKOFFS_EDT = [
    datetime(2026, 9, 18, 0, 15, tzinfo=UTC),    # Thursday night
    datetime(2026, 9, 20, 17, 0, tzinfo=UTC),    # Sunday early
    datetime(2026, 9, 20, 20, 5, tzinfo=UTC),    # Sunday late
    datetime(2026, 9, 20, 20, 25, tzinfo=UTC),
    datetime(2026, 9, 21, 0, 20, tzinfo=UTC),    # Sunday night
    datetime(2026, 9, 22, 0, 15, tzinfo=UTC),    # Monday night
    datetime(2026, 10, 4, 17, 0, tzinfo=UTC),
    datetime(2026, 10, 9, 0, 15, tzinfo=UTC),
    datetime(2027, 11, 5, 0, 15, tzinfo=UTC),
]


class TeamNewsCrons(unittest.TestCase):
    def test_every_kickoff_has_window_crons_after_inactives_in_time(self):
        for k in KICKOFFS + KICKOFFS_EDT:
            lo = k - timedelta(minutes=ci_gate.INACTIVES_MIN - ci_gate.SLACK_MIN)
            hi = k - timedelta(minutes=ci_gate.LAST_START_MIN)
            ts = _times(lo, hi + timedelta(minutes=1), window_only=True)
            self.assertGreaterEqual(len(ts), ci_gate.MIN_WINDOW_CRONS, f"kickoff {k}: window crons {ts}")
            # ... and the gate would let the first of them build.
            self.assertTrue(ci_gate.decide([k], ts[0], [])[0], k)

    def test_no_window_cron_fires_before_inactives(self):
        # Sunday 6 Dec: every window cron is inside some kickoff's window, so no build
        # starts before the inactives it is for (the gate skips the rest anyway).
        day = [k for k in KICKOFFS if k.date() in (datetime(2026, 12, 6).date(), datetime(2026, 12, 7).date())]
        for t in _times(datetime(2026, 12, 6, 6, tzinfo=UTC), datetime(2026, 12, 7, 6, tzinfo=UTC), window_only=True):
            self.assertTrue(ci_gate.open_slots(day, t), t)

    def test_weekly_regular_builds_fit_the_minutes(self):
        week = _times(datetime(2026, 11, 30, tzinfo=UTC), datetime(2026, 12, 7, tzinfo=UTC), window_only=False)
        self.assertEqual(len(week), 19)
        win = _times(datetime(2026, 11, 30, tzinfo=UTC), datetime(2026, 12, 7, tzinfo=UTC), window_only=True)
        # ~7 billed minutes a regular build, one ~8-minute build + 1-minute gate stops a window.
        minutes = 7 * len(week) + 5 * 8 + (len(win) - 5)
        self.assertLess(minutes * 4.35, 1300, (len(week), len(win)))
        # A daylight-time week (Sep-Nov) runs both copies of each window.
        week = _times(datetime(2026, 9, 14, tzinfo=UTC), datetime(2026, 9, 21, tzinfo=UTC), window_only=False)
        self.assertEqual(len(week), 19)
        win = _times(datetime(2026, 9, 14, tzinfo=UTC), datetime(2026, 9, 21, tzinfo=UTC), window_only=True)
        minutes = 7 * len(week) + 5 * 8 + (len(win) - 5)
        self.assertLess(minutes * 4.35, 1300, (len(week), len(win)))


def _final_times(start: datetime, end: datetime) -> list[datetime]:
    cr = _crons(final=True)
    out, t = [], start
    while t < end:
        if any(_fires(c, t) for c in cr):
            out.append(t)
        t += timedelta(minutes=1)
    return out


class FinalWhistle(unittest.TestCase):
    """One fast build once the week's last game is final (owner, 16 Dec 2026: "wrap update needs to happen
    after the last game ended"), read from the schedule."""
    MNF = datetime(2026, 12, 15, 1, 15, tzinfo=UTC)          # Week 15's last game (Monday night)
    FINAL = MNF + timedelta(hours=4)

    def test_yes_once_after_the_last_game_is_final(self):
        lasts = [datetime(2026, 12, 8, 1, 15, tzinfo=UTC), self.MNF]
        self.assertFalse(ci_gate.decide_final(lasts, self.FINAL - timedelta(minutes=1), [])[0], "still on by the clock")
        self.assertTrue(ci_gate.decide_final(lasts, self.FINAL + timedelta(minutes=8), [])[0])
        self.assertTrue(ci_gate.decide_any([], lasts, self.FINAL + timedelta(minutes=8), [])[0])
        # The 04:10 build ran before the final whistle: it doesn't close the window.
        self.assertTrue(ci_gate.decide_final(lasts, self.FINAL + timedelta(minutes=8), [self.MNF + timedelta(hours=3)])[0])

    def test_no_after_a_build_already_ran_after_it(self):
        ran = [self.FINAL + timedelta(minutes=10)]
        self.assertFalse(ci_gate.decide_final([self.MNF], self.FINAL + timedelta(minutes=25), ran)[0])
        self.assertFalse(ci_gate.decide_any([], [self.MNF], self.FINAL + timedelta(minutes=25), ran)[0])

    def test_no_long_after_or_mid_week(self):
        self.assertFalse(ci_gate.decide_final([self.MNF], self.FINAL + ci_gate.FINAL_WINDOW + timedelta(minutes=1), [])[0])
        self.assertFalse(ci_gate.decide_final([], self.FINAL, [])[0])

    def test_last_kickoff_per_week_from_the_schedule(self):
        games = [{"season": "2026", "week": "15", "k": datetime(2026, 12, 11, 1, 15, tzinfo=UTC)},
                 {"season": "2026", "week": "15", "k": self.MNF},
                 {"season": "2026", "week": "16", "k": datetime(2026, 12, 20, 1, 20, tzinfo=UTC)}]
        self.assertEqual(ci_gate.week_last_kickoffs(games, lambda g: g["k"]),
                         [self.MNF, datetime(2026, 12, 20, 1, 20, tzinfo=UTC)])

    def test_every_last_game_has_final_crons_in_the_window(self):
        for last in (self.MNF, datetime(2026, 9, 22, 0, 15, tzinfo=UTC),       # EDT Monday night
                     datetime(2027, 1, 4, 1, 20, tzinfo=UTC)):                 # a Sunday-night last game
            final = last + timedelta(hours=4)
            ts = _final_times(final, final + ci_gate.FINAL_WINDOW + timedelta(minutes=1))
            self.assertGreaterEqual(len(ts), 2, f"{last}: final crons {ts}")
            self.assertTrue(ci_gate.decide_final([last], ts[0], [])[0], last)

    def test_final_crons_cost_little(self):
        # Since 25 Dec 2026 every usual slot's final has crons (AnyGameFinal), not only the week's last
        # game: 15 a week in Dec-Jan (was 8), 14 in Sep-Nov (was 11). About 5 of them build (~8.5 minutes
        # each), the rest stop in the gate (~1): under ~55 minutes a week, ~240 a month with the old ~65.
        dec = _final_times(datetime(2026, 12, 14, tzinfo=UTC), datetime(2026, 12, 21, tzinfo=UTC))
        sep = _final_times(datetime(2026, 9, 14, tzinfo=UTC), datetime(2026, 9, 21, tzinfo=UTC))
        # Confirmed final (25 Dec 2026) adds a long-game cron per slot: 19 in Dec-Jan, 16 in Sep-Oct; the builds
        # stay ~5 (the gate waits while a game isn't complete, so a long game's build moves later, not twice).
        # The final follow-up (25 Dec 2026, R1 and R2) adds a wait-out cron at kickoff + 7 h per slot and Sunday early's
        # 4 h 53 / 5 h 23 crons: 28 in Dec-Jan, 23 in Sep-Oct. Builds stay ~5 on a normal week (each later cron
        # stops in the gate once a build saw the games final). Its fix round adds Sunday early's 22:08 (EST, a
        # 15-minute cron delay still builds by 4 h 30): 29 in Dec-Jan, ~67 minutes a week; the repo is public.
        self.assertLessEqual(len(dec), 29)
        self.assertLessEqual(len(sep), 23)
        for week in (dec, sep):
            self.assertLessEqual(5 * 8.5 + (len(week) - 5) * 1, 67, week)
        self.assertEqual(_final_times(datetime(2026, 6, 1, tzinfo=UTC), datetime(2026, 6, 8, tzinfo=UTC)), [], "off-season")


# Every usual slot's kickoffs (UTC): (label, kickoffs). EST weeks, EDT weeks (an hour earlier), and
# the late-season Saturday nights.
SLOTS = [
    ("Thu night", [datetime(2026, 12, 25, 1, 15, tzinfo=UTC)]),           # HOU@PHI, the 25 Dec case
    ("Sun early", [datetime(2026, 12, 6, 18, 0, tzinfo=UTC)]),
    ("Sun late", [datetime(2026, 12, 6, 21, 5, tzinfo=UTC), datetime(2026, 12, 6, 21, 25, tzinfo=UTC)]),
    ("Sun night", [datetime(2026, 12, 7, 1, 20, tzinfo=UTC)]),
    ("Mon night", [datetime(2026, 12, 8, 1, 15, tzinfo=UTC)]),
    ("Sat night", [datetime(2026, 12, 20, 1, 20, tzinfo=UTC)]),
    ("Sat night", [datetime(2026, 12, 27, 1, 0, tzinfo=UTC)]),
    ("EDT Thu night", [datetime(2026, 9, 18, 0, 15, tzinfo=UTC)]),
    ("EDT Thu night", [datetime(2027, 11, 5, 0, 15, tzinfo=UTC)]),
    ("EDT Sun early", [datetime(2026, 9, 20, 17, 0, tzinfo=UTC)]),
    ("EDT Sun late", [datetime(2026, 9, 20, 20, 5, tzinfo=UTC), datetime(2026, 9, 20, 20, 25, tzinfo=UTC)]),
    ("EDT Sun night", [datetime(2026, 9, 21, 0, 20, tzinfo=UTC)]),
    ("EDT Mon night", [datetime(2026, 9, 22, 0, 15, tzinfo=UTC)]),
]


def _gated_times(start: datetime, end: datetime) -> list[datetime]:
    """Gated crons that run decide_any (final-whistle and team-news; not regular, not new-ranks)."""
    cr = [c for c in _crons(final=None) if not c.startswith("10 ") and c not in ci_gate.RANKS_CRONS]
    out, t = [], start
    while t <= end:
        if any(_fires(c, t) for c in cr):
            out.append(t)
        t += timedelta(minutes=1)
    return out


class AnyGameFinal(unittest.TestCase):
    """A post-game build after every game's final, not only the week's last (owner, 25 Dec 2026: "Smith's
    'final' score is wrong ... It may not happen again"): the board built mid HOU@PHI kept its score for hours."""
    EARLY = datetime(2026, 12, 20, 18, 0, tzinfo=UTC)          # Sunday early, Week 15
    LAST = datetime(2026, 12, 22, 1, 15, tzinfo=UTC)           # the week's last game (Monday night)
    F = EARLY + timedelta(hours=4)

    def test_a_game_that_is_not_the_weeks_last_opens_the_window(self):
        self.assertTrue(ci_gate.decide_final([self.EARLY], self.F + timedelta(minutes=8), [])[0])
        build, why = ci_gate.decide_any([self.EARLY], [self.LAST], self.F + timedelta(minutes=8), [])
        self.assertTrue(build, why)
        self.assertIn("a game went final at 22:00", why)

    def test_a_build_after_the_final_closes_it_and_one_before_does_not(self):
        now = self.F + timedelta(minutes=40)
        self.assertFalse(ci_gate.decide_any([self.EARLY], [self.LAST], now, [self.F + timedelta(minutes=5)])[0])
        # 25 Dec: built at 03:40 UTC mid HOU@PHI (kickoff 01:15): that build doesn't close the window.
        ko = datetime(2026, 12, 25, 1, 15, tzinfo=UTC)
        mid = [datetime(2026, 12, 25, 3, 40, tzinfo=UTC)]
        self.assertTrue(ci_gate.decide_any([ko], [], datetime(2026, 12, 25, 5, 23, tzinfo=UTC), mid)[0])
        self.assertTrue(ci_gate.decide_final([self.EARLY], now, [self.F - timedelta(minutes=1)])[0])

    def test_a_later_final_reopens_it(self):
        a, b = datetime(2026, 12, 20, 21, 5, tzinfo=UTC), datetime(2026, 12, 20, 21, 25, tzinfo=UTC)
        ran = [a + timedelta(hours=4, minutes=5)]                  # built after the 21:05 games, before 21:25's
        self.assertTrue(ci_gate.decide_any([a, b], [self.LAST], b + timedelta(hours=4, minutes=8), ran)[0])
        # ... and the Sunday early post-game build doesn't cover the late games.
        early_built = [self.F + timedelta(minutes=23)]
        self.assertTrue(ci_gate.decide_any([self.EARLY, a, b], [], b + timedelta(hours=4, minutes=8), early_built)[0])

    def test_outside_the_window_or_still_live_no_build(self):
        self.assertFalse(ci_gate.decide_any([self.EARLY], [], self.F + ci_gate.FINAL_WINDOW + timedelta(minutes=1), [])[0])
        live = self.EARLY + timedelta(hours=3, minutes=59)          # on by the clock: nothing is final yet
        self.assertFalse(ci_gate.decide_any([self.EARLY], [], live, [])[0])

    def test_the_weeks_last_game_still_builds_and_says_so(self):
        build, why = ci_gate.decide_any([], [self.LAST], self.LAST + timedelta(hours=4, minutes=8), [])
        self.assertTrue(build)
        self.assertIn("the week's last game", why)
        build, why = ci_gate.decide_any([self.LAST], [self.LAST], self.LAST + timedelta(hours=4, minutes=8), [])
        self.assertIn("the week's last game", why)

    def test_main_passes_every_kickoff_whose_window_may_be_open(self):
        now = datetime(2026, 12, 21, 0, 30, tzinfo=UTC)
        games = [{"season": "2026", "week": "15", "k": self.EARLY},          # final 22:00, 2.5 h ago
                 {"season": "2026", "week": "15", "k": datetime(2026, 12, 18, 1, 15, tzinfo=UTC)},
                 {"season": "2026", "week": "15", "k": self.LAST}]
        kos, lasts = ci_gate.gate_kickoffs(games, lambda g: g["k"], now)
        self.assertIn(self.EARLY, kos)
        self.assertNotIn(datetime(2026, 12, 18, 1, 15, tzinfo=UTC), kos)
        self.assertEqual(lasts, [self.LAST])
        self.assertTrue(ci_gate.decide_any(kos, lasts, now, [])[0])

    def test_every_usual_slot_has_a_gated_cron_for_a_long_game(self):
        # Confirmed final: a game that ends near kickoff + 4 h 30-5 h is caught by a gated cron from kickoff + 5 h 05
        # to the window's end (kickoff + 7 h); the gate waits for it while the feed says it isn't complete.
        for name, kos in SLOTS:
            for k in kos:
                ts = _gated_times(k + timedelta(hours=5, minutes=5), k + ci_gate.GAME_LENGTH + ci_gate.FINAL_WINDOW)
                self.assertTrue(ts, f"{name} {k}: no gated cron after kickoff + 5 h 05")

    def test_every_usual_slot_has_two_gated_crons_after_its_final(self):
        for name, kos in SLOTS:
            final = max(kos) + ci_gate.GAME_LENGTH
            ts = _gated_times(final, final + ci_gate.FINAL_WINDOW)
            self.assertGreaterEqual(len(ts), 2, f"{name} {final}: gated crons {ts}")
            # ... and the first one builds (no week's last game named: any game's final is enough).
            self.assertTrue(ci_gate.decide_any(kos, [], ts[0], [])[0], f"{name} {ts[0]}")


class Gate(unittest.TestCase):
    K = datetime(2026, 11, 29, 18, 0, tzinfo=UTC)

    def test_before_inactives_and_too_late_skip(self):
        self.assertFalse(ci_gate.decide([self.K], self.K - timedelta(minutes=100), [])[0])
        self.assertFalse(ci_gate.decide([self.K], self.K - timedelta(minutes=10), [])[0])
        self.assertTrue(ci_gate.decide([self.K], self.K - timedelta(minutes=60), [])[0])

    def test_one_build_per_window(self):
        now = self.K - timedelta(minutes=50)
        covered = [self.K - timedelta(minutes=80)]          # started after inactives
        self.assertFalse(ci_gate.decide([self.K], now, covered)[0])
        before = [self.K - timedelta(minutes=120)]          # the 16:10 build, before inactives
        self.assertTrue(ci_gate.decide([self.K], now, before)[0])

    def test_late_window_needs_a_build_after_the_later_inactives(self):
        a, b = datetime(2026, 11, 29, 21, 5, tzinfo=UTC), datetime(2026, 11, 29, 21, 25, tzinfo=UTC)
        now = datetime(2026, 11, 29, 20, 8, tzinfo=UTC)
        self.assertTrue(ci_gate.decide([a, b], now, [datetime(2026, 11, 29, 19, 45, tzinfo=UTC)])[0])
        self.assertFalse(ci_gate.decide([a, b], now, [datetime(2026, 11, 29, 20, 0, tzinfo=UTC)])[0])


class WrapCache(unittest.TestCase):
    def test_settled_wrap_is_kept_and_fast_path_keeps_any(self):
        now, day = 1_000_000.0, 86400
        self.assertTrue(wrap.wrap_cache_fresh(now - 3600, now))
        self.assertFalse(wrap.wrap_cache_fresh(now - 2 * day, now))
        self.assertTrue(wrap.wrap_cache_fresh(now - 2 * day, now, settled_after=now - 3 * day))
        self.assertTrue(wrap.wrap_cache_fresh(now - 9 * day, now, any_age=True))


# ---------------------------------------------------------------------------
# Live Sleeper statuses
# ---------------------------------------------------------------------------
class LiveStatusOverlay(unittest.TestCase):
    def test_overlay_reaches_every_sleeper_players_call(self):
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            f = Fetcher(Path(d))
            (Path(d) / "sleeper_players.json").write_text(json.dumps(
                {"1": {"full_name": "QB One", "injury_status": "Questionable"}, "2": {"full_name": "WR", "injury_status": "Out"}}))
            f.status_overlay = {"1": {"injury_status": "Out", "injury_body_part": "Concussion"},
                                "2": {"injury_status": None, "injury_body_part": None}}
            sp = f.sleeper_players()
            self.assertEqual(sp["1"]["injury_status"], "Out")
            self.assertIsNone(sp["2"]["injury_status"])     # cleared since this morning's file


class LiveReportMerge(unittest.TestCase):
    def test_game_day_status_beats_fridays_report_for_every_player(self):
        import matrix as M
        report = {"g1": ("Questionable", "Limited Participation in Practice"), "g2": ("Out", "DNP"), "g3": ("Questionable", None)}
        sp = {"s1": {"injury_status": "Out"}, "s2": {"injury_status": "Questionable"}, "s3": {"injury_status": None},
              "s4": {"injury_status": "IR"}, "s5": {"injury_status": "NA"}}
        ids = {f"s{i}": f"g{i}" for i in range(1, 6)}
        M.merge_live_report(report, sp, ids)
        self.assertEqual(report["g1"], ("Out", "Limited Participation in Practice"))   # inactive on game day
        self.assertEqual(report["g2"], ("Out", "DNP"))                                  # report more serious: kept
        self.assertEqual(report["g3"], ("Questionable", None))                          # no Sleeper status: report stands
        self.assertEqual(report["g4"], ("Out", None))                                   # not on the report: Sleeper's
        # Not with the team (NA) rules him out like IR does: stored in the report's terms (status.py).
        # It used to be stored as "NA", which the chance-of-playing table read as a 60% listing.
        self.assertEqual(report["g5"], ("Out", None))


S, W = 2026, 12
KO ={w: datetime(2026, 9, 6, 17, 0, tzinfo=UTC) + timedelta(weeks=w - 1) for w in range(1, 18)}
STAR, BACKUP = "00-STAR", "00-BACK"


def _ctx():
    games = {}
    for w in range(1, W):
        games[(S, w, "AAA")] = {STAR: {"name": "Star", "db": 38, "epa": 4.0, "pts": 18.0, "fpts": 20.0}}
        games[(S, w, "BBB")] = {"00-BBB": {"name": "Bee", "db": 35, "epa": 0.0, "pts": 14.0, "fpts": 15.0}}
    depth = {S: [("2026-11-20T07:00:00Z", "AAA", STAR, "Star", 1), ("2026-11-20T07:00:00Z", "AAA", BACKUP, "Back", 2)]}
    kos = {(S, w, t): KO[w] for w in range(1, 18) for t in ("AAA", "BBB")}
    return Q.QBContext(games, depth, {}, kos, {STAR: "Star", BACKUP: "Back"})


class QBNewsMovesTheStarter(unittest.TestCase):
    def test_sleeper_out_before_the_report_changes_the_expected_starter(self):
        ctx = _ctx()
        self.assertEqual(ctx.expected_starter("AAA", S, W)[0], STAR)   # cached before the news
        ch = Q.apply_live_status(ctx, S, W, {STAR: "Out", BACKUP: None})
        self.assertEqual([c["sleeper"] for c in ch], ["Out"])
        self.assertEqual(ctx.expected_starter("AAA", S, W), (BACKUP, "injury report"))
        tw = ctx.team_week("AAA", S, W)
        self.assertEqual((tw["starter"], tw["prev_starter"], tw["new_qb"]), ("Back", "Star", 1))
        self.assertEqual(ctx.expected_starter("BBB", S, W)[1], "last game")          # other teams as they were

    def test_any_ruled_out_status_benches_and_questionable_does_not(self):
        for st in ("Out", "Doubtful", "IR", "PUP", "Sus", "Out (Coach's Decision)"):
            ctx = _ctx()
            Q.apply_live_status(ctx, S, W, {STAR: st})
            self.assertEqual(ctx.expected_starter("AAA", S, W)[0], BACKUP, st)
        ctx = _ctx()
        Q.apply_live_status(ctx, S, W, {STAR: "Questionable"})
        self.assertEqual(ctx.expected_starter("AAA", S, W)[0], STAR)

    def test_more_serious_status_wins(self):
        ctx = _ctx()
        ctx.status[(S, W, STAR)] = "Out"                     # the report
        self.assertEqual(Q.apply_live_status(ctx, S, W, {STAR: "Questionable"}), [])
        self.assertEqual(ctx.status[(S, W, STAR)], "Out")

    def test_other_weeks_untouched(self):
        ctx = _ctx()
        Q.apply_live_status(ctx, S, W, {STAR: "Out"})
        self.assertEqual(ctx.expected_starter("AAA", S, W - 1)[0], STAR)

    def test_apply_live_maps_sleeper_ids_for_every_team(self):
        class U:
            id_map = {"s1": STAR, "s2": BACKUP}
        ctx = _ctx()
        Q._CACHE[id(U)] = ctx
        try:
            out = Q.apply_live(U, S, W, {"s1": {"position": "QB", "team": "AAA", "injury_status": "Doubtful", "full_name": "Star"},
                                         "s9": {"position": "WR", "team": "AAA", "injury_status": "Out"}})
        finally:
            Q._CACHE.pop(id(U), None)
        self.assertEqual([(c["name"], c["team"], c["sleeper"]) for c in out], [("Star", "AAA", "Doubtful")])
        self.assertEqual(ctx.expected_starter("AAA", S, W)[0], BACKUP)


class KeyTeammateOut(unittest.TestCase):
    @staticmethod
    def g(snap, share=0.1):
        return {"played": True, "healthy": True, "snap": snap, "share": share, "carry_share": 0.0}

    def cand(self, i, team="ZZZ", mates=(), this=6.0, games=None, pos="WR"):
        return {"id": i, "name": i, "pos": pos, "team": team, "ros": 6.0, "this_week": this,
                "games": games or [self.g(0.55, 0.12)] * 4, "mates_out": list(mates), "new_qb": None, "trending": None}

    def test_every_key_teammate_out_surfaces_its_beneficiaries(self):
        stacked = [self.cand(f"s{i}", games=[self.g(0.80, 0.30), self.g(0.75, 0.28)] + [self.g(0.50, 0.12)] * 3,
                             mates=[{"name": "Minor", "share": 0.16, "status": "out"}]) for i in range(8)]
        wr1 = {"name": "Wide One", "share": 0.285, "status": "out"}
        rb1 = {"name": "Back One", "share": 0.55, "status": "on IR"}
        aaa = [self.cand("a1", "AAA", [wr1], this=8.1), self.cand("a2", "AAA", [wr1], this=6.0),
               self.cand("a3", "AAA", [wr1], this=9.0, pos="TE"), self.cand("a4", "AAA", [wr1], this=3.0)]
        bbb = [self.cand("b1", "BBB", [rb1], this=7.0, pos="RB"), self.cand("b2", "BBB", [rb1], this=4.0, pos="RB")]
        ccc = [self.cand(f"c{i}", "CCC", [{"name": "Tight One", "share": 0.22, "status": "out"}], this=5.0 - i) for i in range(3)]
        rows = spikes.rank(stacked + aaa + bbb + ccc)
        ids = [r["player_id"] for r in rows]
        # Owner's rule (11 Dec 2026, R7): possible new starters lead, by the sign's hit rate x the
        # role's share (the 55% back, then the 28.5% receiver, then the 22% one), each group best
        # projection first; the stacked rows keep their own order after them.
        opens = ["b1", "b2", "a3", "a1", "a2", "c0", "c1", "c2"]
        self.assertEqual(ids[:len(opens)], opens)
        self.assertEqual(ids[len(opens):], [f"s{i}" for i in range(spikes.MAX_ROWS)])
        for want in ("a3", "a1", "b1", "b2", "c0"):
            self.assertIn(want, ids, want)
        self.assertNotIn("a4", ids)                                   # beyond the best per teammate
        self.assertLess(ids.index("b1"), ids.index("a3"))            # a 55% back before a 28.5% receiver
        a1 = next(r for r in rows if r["player_id"] == "a1")
        self.assertEqual(a1["key_mate_out"]["name"], "Wide One")
        # A small role out (16%) isn't key: no extra rows.
        self.assertEqual(len(spikes.rank(stacked)), spikes.MAX_ROWS)


class QBChangeAlert(unittest.TestCase):
    QBC = {"AAA": {"starter": "Back Up", "prev_starter": "Star Arm", "source": "injury report", "starts_last6": 0,
                   "quality_delta": -0.2},
           "BBB": {"starter": "Bee Qb", "prev_starter": "Bee Qb", "source": "depth chart", "starts_last6": 6},
           "CCC": {"starter": "New Guy", "prev_starter": "Old Guy", "source": "depth chart", "starts_last6": 0}}

    def test_rows_name_old_new_source_and_affected(self):
        mine = [{"id": "m1", "name": "My Receiver", "pos": "WR", "team": "AAA"},
                {"id": "m2", "name": "My QB", "pos": "QB", "team": "AAA"},
                {"id": "m3", "name": "Other", "pos": "WR", "team": "BBB"}]
        live = {"AAA": [{"name": "Third Stringer", "sleeper": "IR", "report": None},
                        {"name": "Star Arm", "sleeper": "Out", "report": None}]}
        rows = QC.league_rows(self.QBC, mine, live_changes=live,
                              kickoffs={"AAA": "2026-11-29T21:05:00Z", "CCC": "2026-11-27T20:00:00Z"},
                              now_iso="2026-11-28T12:00:00Z")
        self.assertEqual([r["team"] for r in rows], ["AAA", "CCC"])        # BBB unchanged; mine first
        a = rows[0]
        self.assertEqual((a["old"], a["new"], a["kind"]), ("Star Arm", "Back Up", "first start"))
        self.assertEqual(a["source"], "Star Arm Out on Sleeper (not on the report yet)")   # not the third stringer
        self.assertEqual([m["name"] for m in a["mine"]], ["My Receiver", "My QB"])
        self.assertNotIn("free_agents", a)                                 # not listed (owner, 3 Dec 2026)
        # The board's list: only the team with my players (CCC touches nobody of mine).
        board = QC.rows(self.QBC, mine, live_changes=live)
        self.assertEqual([r["team"] for r in board], ["AAA"])
        self.assertTrue(rows[1]["played"])
        self.assertEqual(rows[1]["source"], "nflverse depth chart")

    def test_sleeper_depth_disagreement_says_check_news_but_not_for_a_suffix(self):
        rows = QC.league_rows({"BBB": self.QBC["BBB"]}, [], sleeper_qb1={"BBB": "Rookie Arm"})
        self.assertEqual(rows[0]["kind"], "check news")
        self.assertEqual(QC.league_rows({"BBB": self.QBC["BBB"]}, [], sleeper_qb1={"BBB": "Bee Qb Jr."}), [])

    def test_sleeper_qb1(self):
        sp = {"1": {"position": "QB", "team": "JAC", "depth_chart_order": 2, "full_name": "B"},
              "2": {"position": "QB", "team": "JAC", "depth_chart_order": 1, "full_name": "A"},
              "3": {"position": "WR", "team": "JAC", "depth_chart_order": 1, "full_name": "W"}}
        self.assertEqual(QC.sleeper_qb1(sp, lambda t: {"JAC": "JAX"}.get(t, t)), {"JAX": "A"})


if __name__ == "__main__":
    unittest.main()
