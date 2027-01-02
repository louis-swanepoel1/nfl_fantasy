"""Bar P4 of reports/registry/private_assets.jsonl: a build without the private assets (scripts/assets.py MANIFEST:
data/models/**, the fitted settings files, the rank history) never crashes, never reads a public copy, takes each
reader's existing fallback, and names each missing file once in the board's warnings.

    python -m unittest tests.test_assets_missing -v

Offline, standard library only (runs with numpy hidden). Each test points a reader's path constant at a missing
temp path; nothing tracked is moved or deleted.
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

import assets  # noqa: E402
import blend_live  # noqa: E402
import blend_model  # noqa: E402
import ecr_hist  # noqa: E402
import keepers  # noqa: E402
import line_estimate  # noqa: E402
import model as M  # noqa: E402
import play_calib  # noqa: E402
import plays_hurt  # noqa: E402
import qb_quality  # noqa: E402
import returns  # noqa: E402
import script_adj  # noqa: E402
import sim  # noqa: E402

# (module, path constant): every private settings file the build reads (model.private_asset_paths).
PARAMS = [
    (sim, "PARAMS_PATH"), (sim, "RANGE_PATH"), (returns, "PARAMS_PATH"), (line_estimate, "PARAMS"),
    (keepers, "PARAMS_PATH"), (keepers, "CARRY_PARAMS_PATH"), (qb_quality, "UPGRADE_PARAMS"),
    (play_calib, "PARAMS_PATH"), (play_calib, "QBK_PARAMS_PATH"), (plays_hurt, "PARAMS_PATH"),
    (script_adj, "TABLE"), (blend_live, "NEXT_BAND"), (ecr_hist, "TRAINING"),
]


def _clear_caches():
    sim._CACHE.clear()
    keepers._CACHE.clear()
    play_calib._cache.clear()
    plays_hurt._cache.clear()
    qb_quality._up_cache = None
    script_adj._cache = None


class Redirect:
    """Point the given (module, attr) constants at <tmp>/missing/<file name> for the duration."""

    def __init__(self, pairs, extra=()):
        self.pairs, self.extra = list(pairs), list(extra)

    def __enter__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.gone = Path(self.tmp.name) / "missing"
        self.saved = [(m, a, getattr(m, a)) for m, a in self.pairs + self.extra]
        for m, a, old in self.saved:
            setattr(m, a, self.gone / Path(old).name)
        _clear_caches()
        return self

    def __exit__(self, *exc):
        for m, a, old in self.saved:
            setattr(m, a, old)
        _clear_caches()
        self.tmp.cleanup()
        return False


def reason(module, attr):
    return assets.missing_reason(getattr(module, attr))


class ParamsMissing(unittest.TestCase):
    """Each settings file: the reader serves its existing default and the board's warnings name the file."""

    def check(self, module, attr, call, default):
        with Redirect([(module, attr)]):
            got = call()                                  # no exception
            self.assertEqual(got, default, f"{module.__name__}.{attr}")
            w = M.private_asset_warnings()
            if Path(getattr(module, attr)) in M.private_asset_paths():
                self.assertIn(reason(module, attr), w)
            else:                                         # read only behind a switch that is off: no line
                self.assertNotIn(reason(module, attr), w)
            self.assertIn("missing: private assets not fetched", reason(module, attr))
            self.assertEqual(len(w), len(set(w)))         # once each

    def test_sim_params(self):
        self.check(sim, "PARAMS_PATH", lambda: sim.load_params(), {})

    def test_range_params(self):
        self.check(sim, "RANGE_PATH", lambda: sim.load_range_params(), {})

    def test_returns_params(self):
        self.check(returns, "PARAMS_PATH", lambda: returns.load_params(), None)

    def test_line_estimate_params(self):
        self.check(line_estimate, "PARAMS", lambda: line_estimate.load_params(), None)

    def test_keepers_params(self):
        self.check(keepers, "PARAMS_PATH", lambda: keepers.load_params(), {})

    def test_keepers_carry_params(self):
        self.check(keepers, "CARRY_PARAMS_PATH", lambda: keepers.carry_derived("WR", 12.0, 14, 25.0, 15), None)

    def test_qb_upgrade_params(self):
        self.check(qb_quality, "UPGRADE_PARAMS", lambda: qb_quality._upgrade_params(), {})

    def test_play_calib(self):
        self.check(play_calib, "PARAMS_PATH", lambda: play_calib.load(), None)

    def test_play_calib_qbk(self):
        self.check(play_calib, "QBK_PARAMS_PATH", lambda: play_calib.load_qbk(), None)

    def test_plays_hurt(self):
        self.check(plays_hurt, "PARAMS_PATH", lambda: plays_hurt.load(), None)

    def test_script_adj(self):
        self.check(script_adj, "TABLE", lambda: script_adj.load(), {})
        with Redirect([(script_adj, "TABLE")]):          # the layer then multiplies by 1 (no table, no layer)
            self.assertEqual(script_adj.adjust("WR", 10.0, 0.6, -3.0, 45.0, None)[0], 1.0)

    def test_next_week_band(self):
        self.check(blend_live, "NEXT_BAND", lambda: blend_live.next_band("WR"), None)

    def test_switch_gated_candidates_count_only_while_on(self):
        with tempfile.TemporaryDirectory() as t:
            off, on = Path(t) / "off.json", Path(t) / "on.json"
            off.write_text('{"on": false}')
            on.write_text('{"on": true}')
            saved = sim.TUNE_SWITCH_PATH, sim.RANGE_SPREAD_SWITCH_PATH
            try:
                with Redirect([(sim, "TUNED_PATH"), (sim, "RANGE_SPREAD_PATH")]):
                    sim.TUNE_SWITCH_PATH = sim.RANGE_SPREAD_SWITCH_PATH = off
                    w = M.private_asset_warnings()
                    self.assertNotIn(reason(sim, "TUNED_PATH"), w)
                    self.assertNotIn(reason(sim, "RANGE_SPREAD_PATH"), w)
                    sim.TUNE_SWITCH_PATH = sim.RANGE_SPREAD_SWITCH_PATH = on
                    w = M.private_asset_warnings()
                    self.assertIn(reason(sim, "TUNED_PATH"), w)
                    self.assertIn(reason(sim, "RANGE_SPREAD_PATH"), w)
            finally:
                sim.TUNE_SWITCH_PATH, sim.RANGE_SPREAD_SWITCH_PATH = saved
                _clear_caches()


class SwitchGated(unittest.TestCase):
    def test_a_file_behind_an_off_switch_raises_no_line(self):
        with tempfile.TemporaryDirectory() as t:
            off = Path(t) / "le_off.json"
            off.write_text('{"readers": {"K": false, "DEF": false, "volume": false}}')
            saved = line_estimate.SWITCH
            try:
                with Redirect([(line_estimate, "PARAMS")]):
                    line_estimate.SWITCH = off
                    self.assertNotIn(reason(line_estimate, "PARAMS"), M.private_asset_warnings())
                    off.write_text('{"readers": {"K": true}}')
                    self.assertIn(reason(line_estimate, "PARAMS"), M.private_asset_warnings())
            finally:
                line_estimate.SWITCH = saved


class RanksMissing(unittest.TestCase):
    """The FantasyPros weekly-rank history missing (and no local pack): no ranks, so RB and TE take the
    rank-free blend, and the warning names the file."""

    def test_rank_free(self):
        with Redirect([(ecr_hist, "TRAINING")], extra=[(ecr_hist, "PACKED")]):
            self.assertIsNone(ecr_hist.provider(cache_dir=Path(tempfile.gettempdir()) / "no_such_cache"))
            rep = blend_live.Report()
            self.assertIsNone(blend_live._ecr(None, [], rep, ("RB", "TE")))
            self.assertIn(reason(ecr_hist, "TRAINING"), M.private_asset_warnings())

    def test_no_public_copy(self):
        """The provider never reaches for a tracked or downloaded copy: only TRAINING, else the local pack."""
        src = (ROOT / "scripts" / "ecr_hist.py").read_text()
        self.assertNotIn("raw.githubusercontent.com/louis-swanepoel1", src)


class BlendMissing(unittest.TestCase):
    """data/models/blend_<pos> missing: that position falls back to own_model through the existing fallback, and
    its plain page line names the private assets."""

    def test_load_models_falls_back(self):
        with tempfile.TemporaryDirectory() as t:
            saved = blend_model.MODELS
            blend_model.MODELS = Path(t) / "models"
            try:
                rep = blend_live.Report()
                models, why = blend_live.load_models(["RB", "WR", "TE"], 2026, 16, rep=rep)
                self.assertEqual(models, {})
                self.assertEqual(why, {"RB": "assets_missing", "WR": "assets_missing", "TE": "assets_missing"})
                self.assertFalse(blend_live.export_present("RB"))
                line = blend_live.fallback_line(["RB", "WR", "TE"], why["RB"])
                self.assertIn("earlier model", line)
                self.assertIn("private assets", line)
                (Path(t) / "models" / "blend_RB").mkdir(parents=True)        # empty folder: still absent
                self.assertFalse(blend_live.export_present("RB"))
            finally:
                blend_model.MODELS = saved

    def test_fast_copy_says_assets(self):
        """A fast build reading the last full build's copy: the export gone reads 'assets_missing', not 'changed'."""
        with tempfile.TemporaryDirectory() as t:
            saved = blend_model.MODELS
            blend_model.MODELS = Path(t) / "models"
            try:
                copy = Path(t) / "copy.json"
                copy.write_text(json.dumps({"season": 2026, "week": 16, "saved_at": "2026-12-26T10:00:00Z",
                                            "pos": ["RB"], "exports": {"RB": "abc"}}))
                kept, code = blend_live._read_copy(copy, 2026, 16, datetime(2026, 12, 26, 12, tzinfo=timezone.utc))
                self.assertIsNone(kept)
                self.assertEqual(code, "assets_missing")
                self.assertIn("assets_missing", blend_live.REASON)
            finally:
                blend_model.MODELS = saved

    def test_present_today_is_loadable(self):
        if not assets.present(ROOT):
            self.skipTest("private assets not fetched: run scripts/assets.py fetch")
        for p in ("RB", "WR", "TE"):
            self.assertTrue(blend_live.export_present(p))


class Board(unittest.TestCase):
    """Integration: the offline fixture board with EVERY private asset path redirected to a missing folder builds,
    lists one warning per missing file, and the same board with the assets present lists none of them."""

    def test_board_without_assets(self):
        import fixtures
        with Redirect(PARAMS, extra=[(ecr_hist, "PACKED")]):
            saved = blend_model.MODELS
            blend_model.MODELS = Path(tempfile.gettempdir()) / "no_such_models_dir"
            try:
                board = M.build_board(fixtures.inputs(with_waivers=True))
            finally:
                blend_model.MODELS = saved
            warnings = board.get("warnings") or []
            read = M.private_asset_paths()
            for m, a in PARAMS:
                self.assertEqual(warnings.count(reason(m, a)), int(Path(getattr(m, a)) in read), f"{m.__name__}.{a}")
            for m, a in [(sim, "PARAMS_PATH"), (returns, "PARAMS_PATH"), (keepers, "PARAMS_PATH"), (ecr_hist, "TRAINING")]:
                self.assertIn(reason(m, a), warnings)     # always read, whatever the switches say
            self.assertTrue(board.get("players"))

    def test_board_with_assets_has_no_asset_warning(self):
        if not assets.present(ROOT):
            self.skipTest("private assets not fetched: run scripts/assets.py fetch")
        import fixtures
        _clear_caches()
        board = M.build_board(fixtures.inputs(with_waivers=False))
        self.assertFalse([w for w in board.get("warnings") or [] if "private assets not fetched" in w])
        self.assertEqual(M.private_asset_warnings(), [])


NO_ASSETS_CHILD = "NO_ASSETS_TREE_CHILD"   # set in the child run, so this class never runs itself again
# The gate suites run in a tree without the private assets (re-check fix round, 2 Jan 2027). The asset suites by
# default (seconds); NO_ASSETS_SUITES=all runs every OFFLINE_TESTS module there (minutes; done once per fix round).
ASSET_SUITES = ("tests.test_assets", "tests.test_assets_missing", "tests.test_private_assets_ci")


def _gate_modules() -> list[str]:
    import re
    m = re.search(r"^  OFFLINE_TESTS: >-\n((?:    .+\n)+)", (ROOT / ".github" / "workflows" / "board.yml").read_text(),
                  re.M)
    return m.group(1).split()


def _tracked_copy(dest: Path) -> None:
    """Every tracked file as it stands in the working tree (uncommitted edits included), nothing untracked: the
    private assets are untracked (tests.test_private_assets_ci), so the copy is a checkout that never fetched them."""
    import shutil
    import subprocess
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    for rel in out.decode().split("\0"):
        src = ROOT / rel
        if rel and src.is_file() and not src.is_symlink():
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest / rel)


@unittest.skipIf(os.environ.get(NO_ASSETS_CHILD), "the child run itself")
@unittest.skipUnless(__import__("shutil").which("git") and (ROOT / ".git").exists(), "needs a git checkout")
class NoAssetsTree(unittest.TestCase):
    """The deploy gate runs its offline suites BEFORE the build; a failed asset fetch must reach the build's fallback
    (own_model with a page warning), so no gate suite may fail or error for want of a MANIFEST asset (skips are fine:
    tests/assets_skip.py)."""

    def test_gate_suites_pass_without_private_assets(self):
        import subprocess
        mods = _gate_modules()
        want = mods if os.environ.get("NO_ASSETS_SUITES") == "all" else [m for m in ASSET_SUITES if m in mods]
        self.assertTrue(want)
        with tempfile.TemporaryDirectory(prefix="no_assets_") as d:
            tree = Path(d) / "repo"
            _tracked_copy(tree)
            self.assertFalse((tree / "data" / "models").exists(), "the copy must lack the private assets")
            self.assertTrue(assets.missing(tree), "the copy must lack the private assets")
            env = {k: v for k, v in os.environ.items() if k not in ("FAST_BUILD", "PYTHONPYCACHEPREFIX")}
            env.update({NO_ASSETS_CHILD: "1", "FAST_BUILD": "0", "PYTHONDONTWRITEBYTECODE": "1"})
            p = subprocess.run([sys.executable, "-m", "unittest", *want], cwd=tree, env=env, capture_output=True,
                               text=True, timeout=3600)
        tail = "\n".join(p.stderr.strip().splitlines()[-25:])
        self.assertEqual(p.returncode, 0, f"a gate suite fails without the private assets:\n{tail}")
        self.assertRegex(p.stderr.strip().splitlines()[-1], r"^OK\b", tail)


if __name__ == "__main__":
    unittest.main()
