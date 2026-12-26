"""The weekly job's wiring of the line-estimate season guard (line_estimate_volume, a frame kind;
reports/line_estimate_live.md, "Weekly guard wiring (26 Dec 2026)"). Offline, standard library (numpy hidden):
the frame children are replaced by a fake runner that writes a synthetic frame.

- a synthetic season whose volume reader (on = the nested pick) is clearly worse than today's estimate for 8 graded
  weeks flags after its sixth graded week, in season_guard's own state format, and the state file reads back;
  five graded weeks stay on watch (the entry's min_weeks);
- no pairs (an empty frame, or arms that never differ) gives no flag, no file and no exception;
- the step skips, without running a child, when the season isn't set up (protocol.CURRENT, this season's params,
  the schedule, a graded target week) or the reader is switched off;
- save_store copies the guard's files only when the run report says it ran ok; the yearly params re-export runs
  only when no copy is this season's, and the build's overlay takes only a later season;
- the workflows carry the two steps (never failing the job) and the build's overlay.
"""
import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev"))

import line_estimate as LE  # noqa: E402
import protocol as P  # noqa: E402
import season_guard as SG  # noqa: E402
import train_weekly as TW  # noqa: E402

S = 2027
ON = {"K": True, "DEF": True, "volume": True}


def frame_rows(last_week, worse=True, first_week=5, per_week=24, same=False):
    """Synthetic frame SKILL rows (frame.py's shape): group C, reads_line, RB/WR/TE, two rows a team-game. With
    worse, the pick (on) misses by about 4 more points than today's estimate (off); same: identical arms."""
    rows = []
    for w in range(first_week, last_week + 1):
        for j in range(per_week):
            act = 6.0 + (j * 7 + w * 3) % 11
            off = act + (1.0 if j % 2 else -1.0) * (0.5 + (j % 3) * 0.3)
            on = off if same else (act + (1.0 if (j + w) % 2 else -1.0) * (4.5 + (j % 4) * 0.4) if worse else off)
            rows.append({"group": "C", "reads_line": True, "pos": ("RB", "WR", "TE")[j % 3], "w": w,
                         "cluster": f"{S}-{w}-g{j // 2}", "vol": {"e0": off, "pick": on}, "actual": act,
                         "id": f"00-00{j:04d}", "s": S})
        rows.append({"group": "A", "reads_line": False, "pos": "WR", "w": w, "cluster": f"{S}-{w}-gA",
                     "vol": {"e0": 1.0, "pick": 30.0}, "actual": 5.0, "id": "00-A"})   # not a line reader
    return rows


class Env:
    """A temp guard folder, frame folder, schedule and this season's params; protocol.CURRENT = S; the reader on."""

    def __init__(self, tc, params_season=S, current=S, switch=ON):
        self.d = Path(tempfile.mkdtemp())
        self.out, self.frame = self.d / "guard", self.d / "lineest"
        self.out.mkdir()
        self.frame.mkdir()
        self.games = self.d / "games.csv"
        self.games.write_text("season,week\n")
        self.params = self.d / "line_estimate_params.json"
        self.params.write_text(json.dumps({"season": params_season, "ratings": {"R_pts": {}}}))
        self.report = self.d / "r.json"
        self.calls = []
        for p in (mock.patch.object(P, "CURRENT", current), mock.patch.object(LE, "load_switch", lambda *a: dict(switch))):
            p.start()
            tc.addCleanup(p.stop)

    def runner(self, rows, rc=0):
        def run(name, season, week):
            self.calls.append(name)
            if name == "frame" and not rc:
                (self.frame / f"frame_SKILL_{season}.json").write_text(json.dumps({"rows": rows}))
            return {"step": f"le_{name}", "s": 0.0, "peak_gb": 0.0, "rc": rc}
        return run

    def go(self, week, rows, rc=0):
        return TW.le_guard_run(S, week, self.report, self.out, params=self.params, games=self.games,
                               frame_dir=self.frame, runner=self.runner(rows, rc))

    def state_file(self):
        return self.out / "season_guard_state.json"


class LineGuardState(unittest.TestCase):
    def test_volume_clearly_worse_flags_after_six_graded_weeks(self):
        e = Env(self)
        r = e.go(12, frame_rows(12))
        self.assertTrue(r["ok"], r)
        self.assertEqual(e.calls, list(TW.LE_STEPS))
        self.assertEqual(r["state"], "flag")
        self.assertGreaterEqual(r["flag_after_week"], 10)          # the sixth graded week (5..10) at the earliest
        doc, warns = SG.load(e.state_file())                        # season_guard's own format, reads back
        self.assertEqual(warns, [])
        ent = next(x for x in doc["changes"] if x["id"] == TW.LE_ID)
        st = ent["seasons"][str(S)]
        self.assertEqual(st["state"], "flag")
        self.assertTrue(SG.fired(ent, S))
        self.assertEqual(st["arms"]["off_arm"]["variant"], "e0")
        self.assertEqual(st["arms"]["on_arm"]["variant"], "pick")
        self.assertLessEqual(st["path"][-1]["z"], P.SEASON_BLOCK_Z)
        pairs = json.loads(gzip.decompress((e.out / TW.LE_ID / f"pairs_{S}.json.gz").read_bytes()))
        self.assertEqual(pairs["id"], TW.LE_ID)
        self.assertEqual(len(pairs["rows"]), 8 * 24)                # group A never counts
        self.assertTrue(all(row[3] != row[2] for row in pairs["rows"][:5]))
        self.assertEqual(json.loads(e.report.read_text())[TW.LE_REPORT_KEY]["state"], "flag")
        # the tell path takes it (CI's season_guard.py take) into the merged state
        dst = e.d / "taken.json"
        ok, w = SG.take(e.state_file(), dst)
        self.assertTrue(ok, w)

    def test_five_graded_weeks_stay_on_watch_and_rows_after_the_week_never_count(self):
        e = Env(self)
        r = e.go(9, frame_rows(12))                                # rows of weeks 10..12 are past the graded week
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["state"], "watch")
        pairs = json.loads(gzip.decompress((e.out / TW.LE_ID / f"pairs_{S}.json.gz").read_bytes()))
        self.assertEqual(max(row[0] for row in pairs["rows"]), 9)

    def test_level_volume_never_flags(self):
        e = Env(self)
        r = e.go(12, frame_rows(12, worse=False, same=False) + [
            {"group": "C", "reads_line": True, "pos": "WR", "w": 5, "cluster": f"{S}-5-gx", "vol": {"e0": 5, "pick": 5.5},
             "actual": 5.0, "id": "x"}])
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["state"], "watch")

    def test_a_flag_stays_for_the_season(self):
        e = Env(self)
        first = e.go(12, frame_rows(12))
        self.assertEqual(first["state"], "flag")
        better = [{"group": "C", "reads_line": True, "pos": "WR", "w": w, "cluster": f"{S}-{w}-g{j // 2}",
                   "vol": {"e0": 6.0 + j % 5 + 10.0, "pick": 6.0 + j % 5}, "actual": 6.0 + j % 5, "id": f"b{j}"}
                  for w in range(13, 17) for j in range(24)]
        r = e.go(16, frame_rows(12) + better)                      # the pick far better after the flag
        self.assertTrue(r["ok"], r)
        st = SG.load(e.state_file())[0]["changes"][-1]["seasons"][str(S)]
        self.assertGreater(st["path"][-1]["z"], P.SEASON_BLOCK_Z)  # no longer clearly worse to date ...
        self.assertEqual((r["state"], r["flag_after_week"]), ("flag", first["flag_after_week"]))   # ... still flagged

    def test_other_entries_in_the_state_file_are_kept(self):
        e = Env(self)
        e.go(12, frame_rows(12))
        doc = json.loads(e.state_file().read_text())
        ids_before = {x["id"] for x in doc["changes"]}
        e.go(12, frame_rows(12))                                   # a re-run replaces only its own entry
        doc2 = json.loads(e.state_file().read_text())
        self.assertEqual(ids_before, {x["id"] for x in doc2["changes"]})
        self.assertEqual(sum(x["id"] == TW.LE_ID for x in doc2["changes"]), 1)


class NoPairsNoFlag(unittest.TestCase):
    def test_empty_frame_no_flag_no_file_no_exception(self):
        e = Env(self)
        r = e.go(12, [])
        self.assertFalse(r["ok"])
        self.assertIn("no graded line-reading", r["why"])
        self.assertFalse(e.state_file().exists())
        self.assertFalse(json.loads(e.report.read_text())[TW.LE_REPORT_KEY]["ok"])

    def test_identical_arms_are_refused(self):
        e = Env(self)
        r = e.go(12, frame_rows(12, same=True))
        self.assertFalse(r["ok"])
        self.assertIn("off equals on", r["why"])
        self.assertFalse(e.state_file().exists())

    def test_a_failed_child_stops_without_a_file(self):
        e = Env(self)
        r = e.go(12, frame_rows(12), rc=1)
        self.assertFalse(r["ok"])
        self.assertEqual(e.calls, ["feed"])
        self.assertIn("le_feed exit 1", r["why"])
        self.assertFalse(e.state_file().exists())


class SkipsWhenNotSetUp(unittest.TestCase):
    def check_skip(self, env, week, word):
        r = env.go(week, frame_rows(12))
        self.assertFalse(r["ok"])
        self.assertIn(word, r["skipped"])
        self.assertEqual(env.calls, [])                            # no child ran
        self.assertFalse(env.state_file().exists())

    def test_protocol_current_is_another_season(self):
        self.check_skip(Env(self, current=S - 1), 12, "isn't set up")

    def test_params_for_another_season(self):
        self.check_skip(Env(self, params_season=S - 1), 12, "today's line")

    def test_no_schedule(self):
        e = Env(self)
        e.games.unlink()
        self.check_skip(e, 12, "no schedule")

    def test_no_graded_target_week(self):
        self.check_skip(Env(self), 4, "no target week graded")

    def test_reader_switched_off(self):
        self.check_skip(Env(self, switch={"K": True, "DEF": True, "volume": False}), 12, "switched off")

    def test_cli_needs_an_ok_run_report(self):
        e = Env(self)
        with mock.patch.object(TW, "le_guard_run") as g:
            self.assertEqual(TW.main(["guard-line", "--season", str(S), "--week", "12", "--report", str(e.report)]), 0)
        g.assert_not_called()


class StoresAndParams(unittest.TestCase):
    def test_save_guard_only_when_the_report_says_ok(self):
        e = Env(self)
        cache = e.d / "cache"
        (cache / "guard" / TW.LE_ID).mkdir(parents=True)
        (cache / "guard" / TW.LE_ID / f"pairs_{S}.json.gz").write_bytes(b"x")
        (cache / "guard" / "season_guard_state.json").write_text("{}")
        b = e.d / "branch"
        e.report.write_text(json.dumps({TW.LE_REPORT_KEY: {"ok": False}, "guard": {"ok": True}}))
        self.assertEqual(TW.save_guard(b, cache, e.report, TW.LE_STORES, TW.LE_REPORT_KEY), [])
        e.report.write_text(json.dumps({TW.LE_REPORT_KEY: {"ok": True}}))
        got = TW.save_guard(b, cache, e.report, TW.LE_STORES, TW.LE_REPORT_KEY)
        self.assertEqual(len(got), 2)
        self.assertTrue((b / "guard" / TW.LE_ID / f"pairs_{S}.json.gz").exists())
        self.assertEqual(TW.save_guard(b, cache, e.report), [])   # the RB arm's key is its own

    def test_params_reexport_only_when_no_copy_is_this_seasons(self):
        e = Env(self, params_season=S - 1)
        calls = []

        def run(name, season, week):
            calls.append(name)
            if name == "params":
                e.params.write_text(json.dumps({"season": season, "ratings": {}}))
            return {"step": f"le_{name}", "s": 0.0, "peak_gb": 0.0, "rc": 0}
        branch = e.d / "bp.json"
        branch.write_text(json.dumps({"season": S, "ratings": {}}))
        self.assertTrue(TW.le_params(S, 2, branch, e.params, run)["ok"])
        self.assertEqual(calls, [])                                # the branch's copy is this season's
        with mock.patch.object(P, "CURRENT", S - 1):
            self.assertIn("isn't set up", TW.le_params(S, 2, None, e.params, run)["why"])
        self.assertEqual(calls, [])
        r = TW.le_params(S, 2, None, e.params, run)
        self.assertEqual((r["ok"], r.get("season"), calls), (True, S, ["feed", "params"]))
        b = e.d / "branch"
        self.assertEqual(TW.save_line_params(b, e.params), [str(b / TW.LE_PARAMS_BRANCH)])
        self.assertEqual(TW.save_line_params(b, e.params), [])    # not newer than the branch's: nothing

    def test_params_failure_never_raises(self):
        e = Env(self, params_season=S - 1)
        r = TW.le_params(S, 2, None, e.params, lambda n, s, w: {"step": f"le_{n}", "s": 0, "peak_gb": 0, "rc": 2})
        self.assertFalse(r["ok"])
        self.assertIn("today's line", r["why"])

    def test_overlay_takes_only_a_later_readable_season(self):
        d = Path(tempfile.mkdtemp())
        dst, src = d / "main.json", d / "branch.json"
        dst.write_text(json.dumps({"season": S - 1, "ratings": {}}))
        src.write_text(json.dumps({"season": S - 1, "ratings": {}, "x": 1}))
        self.assertTrue(TW.le_params_overlay(src, dst).startswith("kept"))
        src.write_text("{broken")
        self.assertTrue(TW.le_params_overlay(src, dst).startswith("kept"))
        src.write_text(json.dumps({"season": S, "ratings": {}}))
        self.assertEqual(TW.le_params_overlay(src, dst), f"branch {S}")
        self.assertEqual(json.loads(dst.read_text())["season"], S)

    def test_stale_params_fall_back_in_the_live_reader(self):
        src = (ROOT / "scripts" / "line_estimate.py").read_text()
        self.assertIn('int(params.get("season", 0)) != int(d.season)', src)


class Workflows(unittest.TestCase):
    def test_train_job_steps_never_fail_the_job(self):
        y = (ROOT / ".github" / "workflows" / "train_blend.yml").read_text()
        for name, cmd in (("Line-estimate params (once a season)", "train_weekly.py line-params "),
                          ("Season guard (line estimate, volume)", "train_weekly.py guard-line ")):
            i = y.index(f"- name: {name}")
            block = y[i:y.index("- name:", i + 10)]
            self.assertIn("continue-on-error: true", block)
            self.assertIn("timeout-minutes:", block)
            self.assertIn(cmd, block)
        self.assertLess(y.index("Season guard (line estimate, volume)"),
                        y.index("- name: Commit the exports and stores"))
        self.assertIn("line-params-overlay ../blend-train/line_estimate/line_estimate_params.json", y)

    def test_build_takes_the_params_overlay(self):
        y = (ROOT / ".github" / "workflows" / "board.yml").read_text()
        i = y.index("- name: Line-estimate params from the training branch")
        block = y[i:y.index("- name:", i + 10)]
        self.assertIn("continue-on-error: true", block)
        self.assertIn("line-params-overlay", block)

    def test_line_feed_follows_the_season(self):
        src = (ROOT / "scripts" / "dev" / "futurenext" / "lines.py").read_text()
        self.assertIn("FIRST, LAST = 2015, int(_P.CURRENT)", src)


if __name__ == "__main__":
    unittest.main()
