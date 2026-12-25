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


# ---------------------------------------------------------------------------
# Round 2, step 2: the scorer (scripts/dev/rbfirst/score_live.py)
# ---------------------------------------------------------------------------
import json  # noqa: E402

import score_live as SL  # noqa: E402

SEAS = (2021, 2022, 2023, 2024)


def _rows(shift_from=None, add=0.0):
    """Synthetic T_live and baseline rows, four seasons; `add` goes on every actual of season >= shift_from."""
    T, B = [], []
    for s in SEAS:
        bump = add if shift_from is not None and s >= shift_from else 0.0
        for i in range(6):
            T.append({"season": s, "week": 2 + i, "gsis": f"t{s}{i}", "team": f"T{i}", "served": 8.0 + i,
                      "actual": 8.0 + i + (s - 2020) + 0.5 * i + bump})
        for i in range(16):
            B.append({"season": s, "week": 2 + i % 6, "gsis": f"b{s}{i}", "team": f"B{i}", "served": 12.0,
                      "actual": 12.0 + 0.1 * i - 0.5 + bump})
    return T, B


def _frame(T, B):
    return [{"season": r["season"], "week": r["week"], "pid": r["gsis"], "team": r["team"], "y": r["actual"],
             "served": r["served"]} for r in T + B]


class LiveScore(unittest.TestCase):
    def test_d_reads_only_earlier_seasons(self):
        T, B = _rows()
        base = SL.live_d(T, B, SEAS)
        self.assertEqual(base[2021], 0.0)
        self.assertTrue(all(base[y] != 0.0 for y in SEAS[1:]))
        for y in SEAS:
            T2, B2 = _rows(shift_from=y, add=50.0)
            d2 = SL.live_d(T2, B2, SEAS)
            for z in SEAS:
                if z <= y:
                    self.assertEqual(d2[z], base[z], (y, z))
        # the T rows alone 50 higher from Y on: every later season's d moves, d_Y does not
        T3 = [dict(r, actual=r["actual"] + (50.0 if r["season"] >= 2022 else 0.0)) for r in T]
        d3 = SL.live_d(T3, B, SEAS)
        self.assertEqual(d3[2022], base[2022])
        self.assertNotEqual(d3[2023], base[2023])

    def test_baseline_drops_live_rows(self):
        T, B = _rows()
        both = B + [dict(T[0])]
        self.assertEqual(len(SL.baseline(both, T)), len(B))

    def test_control_scores_exactly_zero_and_only_live_rows_move(self):
        T, B = _rows()
        frame = _frame(T, B)
        keys, mask = SL.SC.tmask(frame, T)
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            res, c, sub = SL.SC.score_variant(frame, keys, mask, lambda r: 0.0)
        self.assertEqual(res["moved"], 0)
        self.assertEqual(c["gain"], 0.0)
        self.assertTrue(all(x["gain"] == 0.0 for x in c["per"].values()))
        self.assertEqual(sub["gain"], 0.0)
        self.assertEqual(res["pick"]["pooled"]["diff_same"]["diff"], 0.0)
        d = SL.live_d(T, B, SEAS)
        after = SL.SH.after(frame, keys, lambda r: d[r["season"]])
        for r, a, m in zip(frame, after, mask):
            if not m or r["season"] == 2021:
                self.assertEqual(a, r["served"])
            else:
                self.assertEqual(a, max(r["served"] + d[r["season"]], 0.0))

    def test_sat_row_loss_is_abs_d(self):
        self.assertEqual(SL.sat_loss(None, 1.47), 1.47)
        self.assertEqual(SL.sat_loss(None, -0.4), 0.4)
        self.assertAlmostEqual(SL.sat_loss(6.0, 1.47), 1.47)        # served 6, actual 0: |7.47| - |6|
        self.assertAlmostEqual(SL.sat_loss(0.3, -1.0), -0.3)        # floored at 0: the miss can only fall by 0.3
        self.assertEqual(SL.sat_loss(5.0, 0.0), 0.0)
        picks = [{"class": "sat", "season": 2023, "week": 7, "gsis": "x", "team": "LA"},
                 {"class": "T_live", "season": 2023, "week": 7, "gsis": "y", "team": "LA"}]
        rows = SL.sat_rows(picks, [], {2023: 1.25})
        self.assertEqual([(r["gsis"], r["served"], r["loss"]) for r in rows], [("x", None, 1.25)])
        frame = SL.with_sat_frame([], rows)
        self.assertEqual((frame[0]["y"], frame[0]["served"]), (0.0, 0.0))
        self.assertEqual(abs(SL.SH.apply(frame[0]["served"], 1.25) - frame[0]["y"]), rows[0]["loss"])

    def test_report_json_matches_the_registry(self):
        """The committed result: headline numbers equal the registry's primary line; the control is 0; the
        registered reading is applied; the switch is off."""
        import derived_rbfirst as RF
        import protocol as P
        J = json.loads(SL.OUT_JSON.read_text())
        rows = json.loads(SL.ROWS_JSON.read_text())
        e = P.Registry(SL.RL.PATH).entry(SL.LIVE, SL.PRIMARY)
        self.assertTrue(e["primary"])
        self.assertIsNotNone(e["result"])
        self.assertLess(e["registered_at"], e["result_at"])
        v = J["variants"][SL.PRIMARY]
        self.assertEqual(v["cmp"]["gain"], e["result"]["gain"])
        self.assertEqual(v["cmp"]["z"], e["result"]["z"])
        self.assertEqual(v["d"], e["result"]["d"])
        self.assertEqual(v["subset_T"], e["result"]["subset_T"])
        self.assertEqual(v["pick"]["pooled"]["diff_same"], e["result"]["pick_same"])
        self.assertEqual(v["n_T"], rows["counts"]["primary"]["by_class"]["T_live"])
        self.assertEqual(v["n_all"], 7967)
        self.assertEqual(v["d"]["2021"], 0.0)
        self.assertEqual({s: t["n"] for s, t in v["T"].items() if s != "pooled"},
                         {s: c["T_live"] for s, c in rows["counts"]["primary"]["by_season_class"].items()})
        c = J["variants"]["control"]
        self.assertEqual((c["cmp"]["gain"], c["moved"]), (0.0, 0))
        ws = J["variants"]["with_sat"]["sat"]
        self.assertEqual(ws["n"], rows["counts"]["primary"]["by_class"]["sat"])
        for r in ws["rows"]:
            self.assertAlmostEqual(r["loss"], abs(r["d"]) if r["served"] is None else SL.sat_loss(r["served"], r["d"]),
                                   places=4)
        rd = J["reading"]
        self.assertEqual(rd["no_measurable_gain"], (not J["verdicts"][SL.PRIMARY]["adopt"]) or v["cmp"]["z"] < 1.0)
        for name, vd in J["verdicts"].items():
            if name != SL.PRIMARY:
                self.assertFalse(vd["adopt"], name)             # only the registered primary can adopt
        self.assertEqual(RF.ON, frozenset())                    # the switch stays OFF whatever the result
        self.assertEqual(SL.WIRED, RF.SHIFT)


if __name__ == "__main__":
    unittest.main()
