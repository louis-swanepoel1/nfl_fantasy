"""Which day's practice line the card shows, and a cleared mid-week line (owner, 5 Dec 2026, on Etienne:
"You missed news again"). model.practice_note / PracticeLines; the page shows injury.practice_note in the
opened row. Synthetic rows only. No network, no numpy."""
import sys
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import model as MD  # noqa: E402

DNP, LTD, FULL = "Did Not Participate In Practice", "Limited Participation in Practice", "Full Participation in Practice"
REST = "Not injury related - personal matter"
# Week 13 of 2026: JAX and TEN play Sunday 6 Dec 13:00 ET; DAL plays Thursday 10 Dec (another date).
SUN = datetime(2026, 12, 6, 18, 0, tzinfo=timezone.utc)
THU = datetime(2026, 12, 11, 1, 15, tzinfo=timezone.utc)      # Thursday 20:15 ET
GAMES = {"JAX": {"kickoff": SUN}, "TEN": {"kickoff": SUN}, "DAL": {"kickoff": THU}}


def row(gsis, team, practice, status="", reason="", week=13):
    return {"season": "2026", "week": str(week), "team": team, "gsis_id": gsis, "full_name": gsis,
            "position": "RB", "report_primary_injury": reason, "report_status": status,
            "practice_primary_injury": reason, "practice_status": practice}


def lines(rows, refreshed_utc, now, cleared=(), source="sleeper"):
    inp = SimpleNamespace(
        injuries=rows, injury_source=source, season=2026, now=now,
        refreshed={MD.INJURY_FILE_LABEL: {"source_updated_at": refreshed_utc}} if refreshed_utc else {},
        matrix=SimpleNamespace(midweek_cleared={(2026, 13): set(cleared)}))
    return MD.PracticeLines(inp, GAMES, 13)


class PracticeNoteTest(unittest.TestCase):
    def test_thursday_dnp_not_injury_cleared(self):
        """Etienne's case: Thursday's DNP for a personal matter, no status, before the final report:
        the chance doesn't read it, and the card says so."""
        r = row("E", "JAX", DNP, reason=REST)
        pl = lines([r], "2026-12-04T07:00:00Z", datetime(2026, 12, 4, 23, 0, tzinfo=timezone.utc), cleared={"E"})
        self.assertEqual(pl.note(r, "E", None), "DNP Thursday, not injury related: not counted; final report Friday")

    def test_cleared_line_says_not_counted(self):
        """Breaking the rule (the cleared set ignored) reads it as a live line: must differ."""
        r = row("E", "JAX", DNP, reason=REST)
        now = datetime(2026, 12, 4, 23, 0, tzinfo=timezone.utc)
        kept = lines([r], "2026-12-04T07:00:00Z", now).note(r, "E", None)
        self.assertEqual(kept, "DNP Thursday; final report Friday")
        self.assertNotIn("not counted", kept)
        self.assertIn("not counted", lines([r], "2026-12-04T07:00:00Z", now, cleared={"E"}).note(r, "E", None))

    def test_wednesday_limited(self):
        """A file refreshed Thursday morning holds Wednesday's line; an injured limited line with a Sleeper
        listing is read."""
        r = row("L", "TEN", LTD, reason="Ankle")
        pl = lines([r], "2026-12-03T07:01:07Z", datetime(2026, 12, 3, 16, 10, tzinfo=timezone.utc))
        self.assertEqual(pl.note(r, "L", "Questionable"), "Limited Wednesday; final report Friday")

    def test_cleared_injured_limited_names_no_reason(self):
        r = row("L", "TEN", LTD, reason="Ankle")
        pl = lines([r], "2026-12-03T07:01:07Z", datetime(2026, 12, 3, 16, 10, tzinfo=timezone.utc), cleared={"L"})
        self.assertEqual(pl.note(r, "L", None), "Limited Wednesday: not counted; final report Friday")

    def test_final_report_out(self):
        """The file holds the final report (a game status for his team): "Final report: DNP Friday"."""
        r = row("O", "JAX", DNP, status="Out", reason="Knee")
        pl = lines([r], "2026-12-05T07:00:00Z", datetime(2026, 12, 5, 16, 10, tzinfo=timezone.utc))
        self.assertEqual(pl.note(r, "O", "Out"), "Final report: DNP Friday")

    def test_final_by_same_date_team(self):
        """A team playing the same date has statuses: his team's report has ruled too, unlisted or not."""
        mate = row("X", "TEN", DNP, status="Out", reason="Knee")
        r = row("N", "JAX", DNP, reason="Hamstring")
        pl = lines([mate, r], "2026-12-05T07:00:00Z", datetime(2026, 12, 5, 16, 10, tzinfo=timezone.utc))
        self.assertEqual(pl.note(r, "N", None), "Final report: DNP Friday")
        # A Thursday team's statuses (another date) don't rule for a Sunday team.
        dal = row("D", "DAL", DNP, status="Out", reason="Knee")
        pl = lines([dal, r], "2026-12-04T07:00:00Z", datetime(2026, 12, 4, 16, 10, tzinfo=timezone.utc))
        self.assertEqual(pl.note(r, "N", None), "DNP Thursday; final report Friday")

    def test_no_day_in_source(self):
        """No refresh time (or a replay, which reads a past week's final file): no day named, never guessed."""
        r = row("E", "JAX", DNP, reason="Hamstring")
        now = datetime(2026, 12, 4, 23, 0, tzinfo=timezone.utc)
        self.assertEqual(lines([r], None, now).note(r, "E", None), "DNP; final report Friday")
        self.assertEqual(lines([r], "2026-12-04T07:00:00Z", now, source="nflverse").note(r, "E", None),
                         "DNP; final report Friday")
        o = row("O", "JAX", DNP, status="Out", reason="Knee")
        self.assertEqual(lines([o], None, now).note(o, "O", "Out"), "Final report: DNP")

    def test_day_outside_the_teams_week_is_not_named(self):
        """A refresh before the team's first report day, or past its final day while the file hasn't ruled
        for it (the file lags), names no day."""
        r = row("E", "JAX", DNP, reason="Hamstring")
        self.assertIsNone(MD.practice_line_day(datetime(2026, 12, 1, 7, 0, tzinfo=timezone.utc), SUN, False))
        self.assertIsNone(MD.practice_line_day(datetime(2026, 12, 6, 7, 0, tzinfo=timezone.utc), SUN, False))
        # Refreshed Saturday with no statuses for the date: the file lags, so no day; Friday is past, so
        # "final report Friday" is not said either.
        pl = lines([r], "2026-12-05T07:00:00Z", datetime(2026, 12, 5, 16, 10, tzinfo=timezone.utc))
        self.assertEqual(pl.note(r, "E", None), "DNP")

    def test_final_report_day_rule(self):
        self.assertEqual(MD.final_report_day(SUN), date(2026, 12, 4))       # Sunday game: Friday
        self.assertEqual(MD.final_report_day(THU), date(2026, 12, 9))       # Thursday game: Wednesday
        mon = datetime(2026, 12, 8, 1, 15, tzinfo=timezone.utc)              # Monday 20:15 ET
        self.assertEqual(MD.final_report_day(mon), date(2026, 12, 5))       # Saturday

    def test_quiet_rows(self):
        """No practice line, or a full one with no listing: nothing (as before)."""
        now = datetime(2026, 12, 4, 23, 0, tzinfo=timezone.utc)
        f = row("F", "JAX", FULL, reason="Ankle")
        n = row("N", "JAX", "", reason="")
        pl = lines([f, n], "2026-12-04T07:00:00Z", now)
        self.assertIsNone(pl.note(f, "F", None))
        self.assertIsNone(pl.note(n, "N", None))
        self.assertIsNone(pl.note(None, None, None))
        self.assertEqual(pl.note(f, "F", "Questionable"), "Full Thursday; final report Friday")

    # ---- review fixes (reports/practice_note_review.md, "Review fixes") ----------------------------
    def test_refresh_during_report_window_names_no_day(self):
        """D1: a hand-started refresh on Thursday 21:30 UTC (16:30 ET) holds Thursday's line for some teams and
        Wednesday's for the rest: no day is named. The 07:00 UTC run the next morning names Thursday."""
        r = row("E", "JAX", DNP, reason="Hamstring")
        now = datetime(2026, 12, 3, 22, 0, tzinfo=timezone.utc)
        self.assertIsNone(MD.practice_line_day(datetime(2026, 12, 3, 21, 30, tzinfo=timezone.utc), SUN, False))
        self.assertEqual(lines([r], "2026-12-03T21:30:00Z", now).note(r, "E", None), "DNP; final report Friday")
        self.assertEqual(MD.practice_line_day(datetime(2026, 12, 4, 7, 0, tzinfo=timezone.utc), SUN, False),
                         date(2026, 12, 3))

    def test_stale_refresh_on_final_file_names_no_day(self):
        """D6: the `day >= fin` guard. A Thursday 07:00 UTC refresh stamp (Wednesday's line) on a file that
        already holds game statuses for his team: "Final report: DNP", never "DNP Friday" before Friday."""
        o = row("O", "JAX", DNP, status="Out", reason="Knee")
        pl = lines([o], "2026-12-03T07:00:00Z", datetime(2026, 12, 3, 16, 10, tzinfo=timezone.utc))
        self.assertEqual(pl.note(o, "O", "Out"), "Final report: DNP")
        self.assertIsNone(MD.practice_line_day(datetime(2026, 12, 3, 7, 0, tzinfo=timezone.utc), SUN, True))

    def test_thursday_team_monday_line_names_no_day(self):
        """D4: nflverse's practice text doesn't mark an estimate (2020-26 values: Full / Limited / Did Not
        Participate, blank), and a Thursday team's Monday line is usually one: Monday is not named. Its Tuesday
        line is."""
        r = row("D", "DAL", DNP, reason="Ankle")
        mon_line = lines([r], "2026-12-08T07:00:00Z", datetime(2026, 12, 8, 16, 10, tzinfo=timezone.utc))
        self.assertEqual(mon_line.note(r, "D", "Questionable"), "DNP; final report Wednesday")
        tue_line = lines([r], "2026-12-09T07:00:00Z", datetime(2026, 12, 9, 16, 10, tzinfo=timezone.utc))
        self.assertEqual(tue_line.note(r, "D", "Questionable"), "DNP Tuesday; final report Wednesday")
        # A Sunday team's Monday stays outside its window anyway (its first day is Wednesday).
        self.assertIsNone(MD.practice_line_day(datetime(2026, 12, 1, 7, 0, tzinfo=timezone.utc), SUN, False))


class ReportRowTest(unittest.TestCase):
    def test_current_team_row_wins(self):
        """D3: two rows for one player (traded mid-week): his current team's row, wherever it sits in the file."""
        old, new = row("G1", "TEN", DNP, reason="Knee"), row("G1", "JAX", LTD, reason="Knee")
        sp = {"full_name": "G1", "team": "JAX"}
        for order in ([new, old], [old, new]):
            inp = SimpleNamespace(injuries=order, week=13)
            self.assertIs(MD._report_row(inp, sp, "G1"), new)
        # One row: it stands, whatever its team.
        self.assertIs(MD._report_row(SimpleNamespace(injuries=[old], week=13), sp, "G1"), old)


class BoardPracticeNoteTest(unittest.TestCase):
    """build_board writes the note on the card and in the injury flag, in place of the raw practice text."""

    def test_board_card_and_flag(self):
        import fixtures
        inp = fixtures.inputs()
        sp = inp.sleeper_players["6"]       # Quest Foxtrot, BBB, Sleeper: Questionable (Hamstring)
        inp.injuries = list(inp.injuries) + [{
            "season": "2026", "week": str(inp.week), "team": "BBB", "gsis_id": "", "full_name": sp["full_name"],
            "position": "WR", "report_primary_injury": "Hamstring", "report_status": "",
            "practice_primary_injury": "Hamstring", "practice_status": DNP}]
        inp.refreshed = {MD.INJURY_FILE_LABEL: {"source_updated_at": "2026-10-09T07:00:00Z"}}   # Friday: Thursday's line
        b = MD.build_board(inp)
        p = next(x for x in b["players"] if x["id"] == "6")
        self.assertEqual(p["injury"].get("practice_note"), "DNP Thursday; final report Friday")
        flag = next(f["text"] for f in p["flags"] if f["code"] == "injury")
        self.assertIn("Questionable (Hamstring); DNP Thursday; final report Friday", flag)
        self.assertNotIn("practice: Did Not", flag)

    def test_note_failure_is_soft(self):
        """D5: a row whose note raises leaves a warning, and the board still builds."""
        import fixtures
        from unittest import mock
        inp = fixtures.inputs()
        with mock.patch.object(MD.PracticeLines, "note", side_effect=KeyError("team")):
            b = MD.build_board(inp)
        self.assertTrue(b["players"])
        self.assertTrue(any("Practice-line days unavailable (KeyError)" in w for w in b.get("warnings") or []),
                        b.get("warnings"))


if __name__ == "__main__":
    unittest.main()
