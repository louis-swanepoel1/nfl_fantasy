"""RB first game, round 2: the live rule's historical row builder (scripts/dev/rbfirst/live_rows.py team_week) on
synthetic team-weeks. It must call model.rb_first_team and derived_rbfirst.applies as the live build does, with the
registered out sources (reg_live.py): report (expected out), reserve (RES), gone (no row, CUT/RET/TRD/TRC); never
INA. Offline, standard library (runs with numpy hidden)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "scripts", ROOT / "scripts" / "dev" / "rbfirst"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import live_rows as LR  # noqa: E402
import model as M  # noqa: E402
import status as AV  # noqa: E402

LEAD, NEXT, THIRD = "00-lead", "00-next", "00-third"
SHARES = {LEAD: 0.55, NEXT: 0.30, THIRD: 0.10}
PLAYED = {LEAD, NEXT, THIRD}


def roster(lead=("RB", "ACT"), nxt=("RB", "ACT"), third=("RB", "ACT")):
    r = {NEXT: nxt, THIRD: third}
    if lead is not None:
        r[LEAD] = lead
    return r


def run(rost=None, report=None, shares=None, played=PLAYED, pos_of=None, reserve=True):
    return LR.team_week(rost if rost is not None else roster(), report or {}, shares or SHARES, played,
                        pos_of or {LEAD: "RB", NEXT: "RB", THIRD: "RB"}, AV.expected_out, reserve=reserve)


class LiveRows(unittest.TestCase):
    def test_out_and_doubtful_make_the_top_present_back_a_pick(self):
        for st in ("Out", "Doubtful"):
            x = run(report={LEAD: st})
            self.assertEqual(x["pick"], NEXT, st)
            self.assertEqual(x["out"], {LEAD: ["report"]})
            self.assertAlmostEqual(x["new"], 0.55)

    def test_questionable_and_note_are_not_out(self):
        for st in ("Questionable", "Note", None):
            x = run(report={LEAD: st})
            self.assertIsNone(x["pick"], st)
            self.assertEqual(x["top1"], LEAD)

    def test_reserve_list_is_out(self):
        x = run(roster(lead=("RB", "RES")))
        self.assertEqual(x["pick"], NEXT)
        self.assertEqual(x["out"], {LEAD: ["reserve"]})

    def test_gone_no_roster_row_or_released(self):
        x = run(roster(lead=None))                    # no row on this team: a back by his stat lines
        self.assertEqual((x["pick"], x["out"]), (NEXT, {LEAD: ["gone"]}))
        for st in ("CUT", "RET", "TRD", "TRC"):
            x = run(roster(lead=("RB", st)))
            self.assertEqual((x["pick"], x["out"]), (NEXT, {LEAD: ["gone"]}), st)
        x = run(roster(lead=None), pos_of={LEAD: "WR", NEXT: "RB", THIRD: "RB"})
        self.assertIsNone(x["pick"])                  # not a back by his stat lines: not out, no event

    def test_inactive_never_out(self):
        x = run(roster(lead=("RB", "INA")))
        self.assertIsNone(x["pick"])
        self.assertEqual(x["top1"], LEAD)
        x = run(roster(nxt=("RB", "INA")), report={LEAD: "Out"})    # an INA top present back is still the pick
        self.assertEqual(x["pick"], NEXT)
        self.assertIn(NEXT, x["present"])

    def test_missed_previous_game_gives_no_pick(self):
        x = run(report={LEAD: "Out"}, played={NEXT, THIRD})
        self.assertIsNone(x["pick"])
        self.assertEqual(x["new"], 0.0)

    def test_tie_names_nobody(self):
        x = run(report={LEAD: "Out"}, shares={LEAD: 0.55, NEXT: 0.20, THIRD: 0.20})
        self.assertIsNone(x["top1"])
        self.assertIsNone(x["pick"])

    def test_share_under_key_share(self):
        x = run(report={LEAD: "Out"}, shares={LEAD: 0.39, NEXT: 0.30, THIRD: 0.10})
        self.assertIsNone(x["pick"])
        self.assertEqual(x["top1"], NEXT)

    def test_report_only_ignores_reserve(self):
        x = run(roster(lead=("RB", "RES")), reserve=False)
        self.assertIsNone(x["pick"])
        self.assertEqual(x["top1"], LEAD)            # a RES back is present under the literal reading
        x = run(report={LEAD: "Out"}, reserve=False)
        self.assertEqual(x["pick"], NEXT)

    def test_not_a_back_by_roster_position(self):
        x = run(roster(lead=("WR", "RES")))
        self.assertIsNone(x["pick"])
        self.assertEqual(x["top1"], NEXT)            # the WR with a carry share is not a back: no event

    def test_reproduces_model_rb_first_team(self):
        cases = [dict(report={LEAD: "Out"}), dict(rost=roster(lead=("RB", "RES"))), dict(),
                 dict(report={LEAD: "Doubtful"}, played={NEXT})]
        for c in cases:
            x = run(**c)
            res = M.rb_first_team({g: g for g in x["present"]}, {g: g for g in x["out"]}, SHARES,
                                  c.get("played", PLAYED))
            top = next((g for g, (t, _) in res.items() if t), None)
            self.assertEqual(x["top1"], top)

    def test_out_sources_order(self):
        self.assertEqual(LR.out_sources("RES", "Out", True, AV.expected_out), ["report", "reserve"])
        self.assertEqual(LR.out_sources("RES", "Out", True, AV.expected_out, reserve=False), ["report"])
        self.assertEqual(LR.out_sources(None, None, False, AV.expected_out), ["gone"])
        self.assertEqual(LR.out_sources("INA", "Questionable", True, AV.expected_out), [])


if __name__ == "__main__":
    unittest.main()
