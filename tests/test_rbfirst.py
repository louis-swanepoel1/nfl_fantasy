"""RB first game (research): the registered shift's arithmetic, offline, synthetic rows, standard library only.
Definitions: scripts/dev/rbfirst/reg.py's docstring. Each rule here fails when it is deliberately broken."""
import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / "scripts" / "dev"
for p in (ROOT / "scripts", DEV / "mategap"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))


def _own(name):
    spec = importlib.util.spec_from_file_location(f"rbfirst_{name}", DEV / "rbfirst" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


SH, REG, M = _own("shift"), _own("reg"), _own("measure")
import lean as LN  # noqa: E402  (mategap/lean.py; standard library)

SEASONS = (2021, 2022, 2023)


def row(season, week, gsis, served, actual, team="AAA"):
    return {"season": season, "week": week, "gsis": gsis, "pid": gsis, "team": team, "served": served,
            "actual": actual, "y": actual}


def rows(season, n, resid, tag, served=10.0):
    return [row(season, 1 + i % 17, f"{tag}{season}_{i}", served, served + resid) for i in range(n)]


class Estimate(unittest.TestCase):
    def test_shrinkage_n_over_n_plus_20(self):
        T, B = rows(2021, 20, 3.0, "t"), rows(2021, 50, 1.0, "b")
        self.assertAlmostEqual(SH.estimate(T, B), 20 / 40 * 2.0)
        self.assertAlmostEqual(SH.estimate(T[:5], B), 5 / 25 * 2.0)
        self.assertAlmostEqual(SH.estimate(T, B, k=0), 2.0)
        self.assertAlmostEqual(SH.estimate(T, B, k=50), 20 / 70 * 2.0)
        self.assertEqual(SH.K, 20)
        self.assertEqual(REG.K, 20)

    def test_median_not_mean(self):
        T = rows(2021, 19, 2.0, "t") + [row(2021, 3, "big", 10.0, 110.0)]
        B = rows(2021, 30, 0.0, "b")
        self.assertAlmostEqual(SH.estimate(T, B, k=0), 2.0)
        self.assertAlmostEqual(SH.estimate(T, B, k=0, how="mean"), (19 * 2.0 + 100.0) / 20)

    def test_net_of_the_no_sign_baseline(self):
        T, B = rows(2021, 20, 3.0, "t"), rows(2021, 30, 1.0, "b")
        self.assertAlmostEqual(SH.estimate(T, B, k=0), 2.0)
        self.assertAlmostEqual(SH.estimate(T, B, k=0, net=False), 3.0)
        self.assertEqual(SH.estimate(T, [], k=0), 0.0)           # nothing to net against

    def test_not_clipped_at_zero(self):
        self.assertAlmostEqual(SH.estimate(rows(2021, 20, -3.0, "t"), rows(2021, 30, 1.0, "b"), k=0), -4.0)


class BySeason(unittest.TestCase):
    def setUp(self):
        self.T = rows(2021, 20, 3.0, "t") + rows(2022, 20, 5.0, "t") + rows(2023, 20, 9.0, "t")
        self.B = rows(2021, 40, 1.0, "b") + rows(2022, 40, 1.0, "b") + rows(2023, 40, 1.0, "b")

    def test_first_season_unchanged(self):
        d = SH.by_season(self.T, self.B, SEASONS)
        self.assertEqual(d[2021], 0.0)

    def test_earlier_seasons_only(self):
        d = SH.by_season(self.T, self.B, SEASONS)
        self.assertAlmostEqual(d[2022], 20 / 40 * 2.0)            # 2021's rows alone
        self.assertAlmostEqual(d[2023], 40 / 60 * 3.0)            # median of 20 x 3 and 20 x 5 = 4, less 1
        # a future season's rows cannot move d_Y: change 2023 wildly
        T2 = [dict(r, actual=r["actual"] - 50.0) if r["season"] >= 2023 else r for r in self.T]
        B2 = [dict(r, actual=r["actual"] - 50.0) if r["season"] >= 2023 else r for r in self.B]
        d2 = SH.by_season(T2, B2, SEASONS)
        self.assertEqual((d2[2021], d2[2022], d2[2023]), (d[2021], d[2022], d[2023]))
        self.assertNotEqual(d2["next"], d["next"])                 # the 2024 value does read 2023
        T3 = [dict(r, actual=r["actual"] + 50.0) if r["season"] == 2022 else r for r in self.T]
        d3 = SH.by_season(T3, self.B, SEASONS)
        self.assertEqual(d3[2022], d[2022])                        # its own season never
        self.assertNotEqual(d3[2023], d[2023])

    def test_by_week_reads_earlier_weeks_only(self):
        T = [row(2021, 2, "a", 10, 14), row(2021, 5, "b", 10, 16), row(2022, 1, "c", 10, 30)]
        B = [row(2021, 1, "x", 10, 10), row(2021, 4, "y", 10, 10), row(2022, 1, "z", 10, -90)]
        d = SH.by_week(T, B, k=0)
        self.assertEqual(d[(2021, 2)], 0.0)                       # no earlier T row
        self.assertAlmostEqual(d[(2021, 5)], 4.0)                 # week 2's row, same season
        self.assertAlmostEqual(d[(2022, 1)], 5.0)                 # both 2021 rows; its own week's rows unread


class Apply(unittest.TestCase):
    def test_floor_at_zero(self):
        self.assertEqual(SH.apply(0.5, -2.0), 0.0)
        self.assertEqual(SH.apply(3.0, 1.5), 4.5)

    def test_non_t_rows_untouched(self):
        frame = [row(2022, 1, "t1", 8.0, 12.0), row(2022, 1, "o1", 8.0, 12.0), row(2022, 2, "t1", 7.0, 9.0)]
        keys = {(2022, 1, "t1")}
        self.assertEqual(SH.after(frame, keys, lambda r: 2.0), [10.0, 8.0, 7.0])

    def test_control_scores_exactly_zero(self):
        frame = [row(2021 + i % 3, 1 + i % 5, f"p{i}", -0.3 + 0.7 * i, 1.1 * i, f"T{i % 4}") for i in range(90)]
        keys = {SH.key_of(r) for r in frame[::3]}
        a = [r["served"] for r in frame]
        b = SH.after(frame, keys, lambda r: 0.0)
        self.assertEqual(a, b)                                    # a negative served number too: exactly as served
        c = LN.compare([r["y"] for r in frame], a, b, [r["season"] for r in frame],
                       [f"{r['season']}|{r['week']}|{r['team']}" for r in frame], seasons=SEASONS)
        self.assertEqual(c["gain"], 0.0)
        self.assertTrue(all(d["gain"] == 0.0 and d["z"] == 0.0 for d in c["per"].values()))

    def test_shift_lowers_the_miss_when_we_are_under(self):
        frame = [row(2022, 1 + i % 9, f"p{i}", 10.0, 13.0, f"T{i % 5}") for i in range(40)]
        keys = {SH.key_of(r) for r in frame[:10]}
        b = SH.after(frame, keys, lambda r: 2.0)
        s = LN.pooled_subset([r["y"] for r in frame], [r["served"] for r in frame], b,
                             [f"{r['week']}|{r['team']}" for r in frame], [SH.key_of(r) in keys for r in frame])
        self.assertAlmostEqual(s["gain"], 2.0)
        self.assertEqual(s["n"], 10)


class Targets(unittest.TestCase):
    def test_t_and_b_selection(self):
        base = {"group": "RB", "seat": "top1", "cls": "event", "since": 1, "served": 9.0, "pos": "RB", "s": 0.5}
        rs = [dict(base, id=1), dict(base, id=2, since=2), dict(base, id=3, seat="standin"),
              dict(base, id=4, served=None), dict(base, id=5, cls="nosign", since=None),
              dict(base, id=6, cls="mid", since=None), dict(base, id=7, group="REC", pos="WR")]
        T, B = M.targets(rs)
        self.assertEqual([r["id"] for r in T], [1])
        self.assertEqual([r["id"] for r in B], [5])
        self.assertEqual([r["id"] for r in M.seat_rows(rs, "RB", "top1", "event", "2+")], [2])


class Registration(unittest.TestCase):
    def test_one_primary_registered_before_any_result(self):
        every = [json.loads(x) for x in REG.PATH.read_text().splitlines() if x.strip()]
        es = [e for e in every if e["idea"] in (REG.SHIFT, REG.MEASURE)]      # round 1; round 2: RegistrationLive
        prim = [e for e in es if e["kind"] == "register" and e["primary"]]
        self.assertEqual([(e["idea"], e["variant"]) for e in prim], [(REG.SHIFT, "net_median_k20")])
        first_result = min((e["at"] for e in es if e["kind"] == "result"), default="9")
        self.assertLess(prim[0]["at"], first_result)             # the primary before any result at all
        at = {(e["idea"], e["variant"]): e["at"] for e in es if e["kind"] == "register"}
        for e in es:                                             # every variant before its own result
            if e["kind"] == "result":
                self.assertLess(at[(e["idea"], e["variant"])], e["at"])
        late = sorted(v for (i, v), t in at.items() if t > first_result)
        self.assertEqual(late, ["split_matrix_flag"])            # the one diagnostic added later; never a primary
        self.assertEqual((REG.CLOSE, REG.SEED), (1.0, 20261225))
        registered = {(e["idea"], e["variant"]) for e in es if e["kind"] == "register"}
        self.assertTrue({(REG.SHIFT, v) for _, v, _ in REG.DIAG if _ == REG.SHIFT} <= registered)


class RegistrationLive(unittest.TestCase):
    """Round 2 (scripts/dev/rbfirst/reg_live.py): the live rule's primary is its own idea, registered after round 1
    and before any of its own results; round 1's primary is untouched."""

    def test_live_primary_registered_before_its_results(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("rbfirst_reg_live", Path(REG.__file__).with_name("reg_live.py"))
        RL = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(RL)
        every = [json.loads(x) for x in REG.PATH.read_text().splitlines() if x.strip()]
        es = [e for e in every if e["idea"] in (RL.LIVE, RL.LIVE_MEASURE)]
        prim = [e for e in es if e["kind"] == "register" and e["primary"]]
        self.assertEqual([(e["idea"], e["variant"]) for e in prim], [(RL.LIVE, "live_net_median_k20")])
        first_result = min((e["at"] for e in es if e["kind"] == "result"), default="9")
        self.assertLess(prim[0]["at"], first_result)
        at = {(e["idea"], e["variant"]): e["at"] for e in es if e["kind"] == "register"}
        for e in es:
            if e["kind"] == "result":
                self.assertLess(at[(e["idea"], e["variant"])], e["at"])
        self.assertTrue({(i, v) for i, v, _ in RL.DIAG} <= set(at))
        r1 = [e for e in every if e["kind"] == "register" and e["primary"] and e["idea"] == REG.SHIFT]
        self.assertEqual([e["variant"] for e in r1], ["net_median_k20"])
        self.assertLess(r1[0]["at"], prim[0]["at"])
        self.assertEqual((RL.K, RL.CLOSE, RL.SEED), (REG.K, REG.CLOSE, REG.SEED))


if __name__ == "__main__":
    unittest.main()
