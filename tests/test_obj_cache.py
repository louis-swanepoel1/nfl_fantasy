"""Caches keyed by a build's matrix (`U`) never outlive it (scripts/obj_cache.py).

CI flake, 26 Dec 2026 (reports/board_test_determinism.md): qb_context._CACHE was keyed by id(U)
and kept forever, so a later build whose stub matrix was given a freed U's id read that U's QB
context: one fixture board had a QB block, the next (same inputs) didn't. Each test here builds an
entry, frees its object and checks the entry is gone, which the old caches failed.
"""
import gc
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import def_absences  # noqa: E402
import def_components  # noqa: E402
import obj_cache  # noqa: E402
import qb_avail  # noqa: E402
import qb_context  # noqa: E402
import qb_proj  # noqa: E402
import qb_quality  # noqa: E402
import qb_rush  # noqa: E402
import team_state  # noqa: E402


def stub():
    """A matrix as thin as the board tests' (type("U", ...)): no history to build from."""
    return type("U", (), {"f": None, "raw": {}, "schedule": [], "scoring": {}, "current": 2000, "id_map": {}})()


class Helper(unittest.TestCase):
    def test_entry_dropped_when_object_freed(self):
        cache, u = {}, stub()
        key = id(u)
        self.assertEqual(obj_cache.get(cache, u, lambda: "ctx"), "ctx")
        self.assertEqual(obj_cache.get(cache, u, lambda: "other"), "ctx")      # built once
        del u
        gc.collect()
        self.assertNotIn(key, cache)

    def test_failed_build_stores_nothing(self):
        cache, u = {}, stub()
        with self.assertRaises(AttributeError):
            obj_cache.get(cache, u, lambda: u.missing)
        self.assertEqual(cache, {})

    def test_custom_key_dropped_too(self):
        cache, u = {}, stub()
        key = (id(u), 2026, 12)
        obj_cache.get(cache, u, lambda: 1, key=key)
        del u
        gc.collect()
        self.assertNotIn(key, cache)

    def test_newer_entry_under_the_key_survives(self):
        cache, u = {}, stub()
        key = id(u)
        obj_cache.remember(cache, u, "old")
        cache[key] = "new"                    # replaced by hand (tests do this): not ours to drop
        del u
        gc.collect()
        self.assertEqual(cache.pop(key), "new")

    def test_object_without_weakrefs_is_kept_alive(self):
        cache, sched = {}, [{"season": 2026}]
        key = id(sched)
        obj_cache.remember(cache, sched, "prior", key=key)
        del sched
        gc.collect()
        self.assertEqual(obj_cache._PINNED[key], [{"season": 2026}])           # alive: its id can't be reused
        obj_cache._PINNED.pop(key)
        cache.clear()


class ModuleCaches(unittest.TestCase):
    """Every per-matrix cache in the live model drops a freed matrix's entry."""

    def gone(self, cache, call, key_of=id):
        """Patched builders are plain lambdas: a Mock would keep the matrix alive in its call record."""
        u = stub()
        key = key_of(u)
        call(u)
        self.assertIn(key, cache)
        del u
        gc.collect()
        self.assertNotIn(key, cache, "a freed matrix's entry would be read by a later matrix given its id")

    def test_qb_context(self):
        with mock.patch.object(qb_context, "build", lambda *a, **k: object()):
            self.gone(qb_context._CACHE, qb_context.context_for)

    def test_qb_proj(self):
        with mock.patch.object(qb_proj, "build", lambda *a, **k: object()):
            self.gone(qb_proj._CACHE, qb_proj.projector_for)

    def test_qb_avail(self):
        with mock.patch.object(qb_avail, "build", lambda *a, **k: object()), \
                mock.patch.object(qb_context, "context_for", lambda *a, **k: object()):
            self.gone(qb_avail._CACHE, qb_avail.avail_for)

    def test_qb_rush(self):
        with mock.patch.object(qb_rush, "RushModel", lambda *a, **k: object()), \
                mock.patch.object(qb_context, "context_for", lambda *a, **k: object()):
            self.gone(qb_rush._CACHE, qb_rush.model_for)

    def test_qb_quality(self):
        with mock.patch.object(qb_quality, "QBQuality", lambda *a, **k: object()), \
                mock.patch.object(qb_quality, "_draft_table", lambda *a, **k: {}):
            self.gone(qb_quality._CACHE, qb_quality.quality_for)

    def test_def_absences_none_too(self):
        """A matrix with no history caches None: that None must not answer a later matrix."""
        self.gone(def_absences._CACHE, def_absences.absences_for)

    def test_def_components_history(self):
        self.gone(def_components._CACHE, def_components.history_for)

    def test_team_state_prior_keeps_its_schedule(self):
        sched = [{"season": 2019}]
        team_state.preseason_prior(sched, 2019)
        self.assertIn(id(sched), obj_cache._PINNED)      # a list can't be weakly referenced: pinned, not reused


class BoardTwice(unittest.TestCase):
    """The board test's stub matrix (tests/test_blend_live.py) leaves nothing behind once freed."""

    def test_stub_board_leaves_no_entry(self):
        caches = {"qb_context": qb_context._CACHE, "def_absences": def_absences._CACHE,
                  "def_components": def_components._CACHE}
        u = stub()
        key = id(u)
        for fn in (qb_context.context_for, def_absences.absences_for, def_components.history_for):
            try:
                fn(u)
            except Exception:  # noqa: BLE001 - the stub may fail to build: then nothing is stored
                pass
        del u
        gc.collect()
        for name, cache in caches.items():
            self.assertNotIn(key, cache, name)

if __name__ == "__main__":
    unittest.main()
