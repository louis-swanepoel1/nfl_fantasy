"""Caches keyed by one object's identity (a build's matrix, `U`), with the entry dropped when the
object is freed.

`id(U)` alone is not a safe key: CPython reuses a freed object's id for the next object of a
similar size, so a later build's `U` could read the context an earlier, freed `U` left behind (one
board with a QB block, the next without; reports/board_test_determinism.md). Every entry stored
here is removed when its object is garbage collected; an object that can't be weakly referenced is
kept alive instead, so its id is never reused while the entry stands.

    value = obj_cache.get(_CACHE, U, lambda: build(U))            # keyed id(U)
    value = obj_cache.get(_MODELS, U, make, key=(id(U), s, w))    # any key tied to U's life

A build that raises stores nothing (the next call tries again); a build that returns None stores
None, as the callers did before.
"""
from __future__ import annotations

import weakref

_PINNED: dict[int, object] = {}   # objects without weak references: kept alive while cached


def _forget(cache: dict, key, value) -> None:
    if key in cache and cache[key] is value:
        del cache[key]


def remember(cache: dict, obj, value, key=None):
    """cache[key] = value (key defaults to id(obj)) until obj is freed; returns value."""
    key = id(obj) if key is None else key
    cache[key] = value
    try:
        fin = weakref.finalize(obj, _forget, cache, key, value)
        fin.atexit = False
    except TypeError:
        _PINNED[id(obj)] = obj
    return value


def get(cache: dict, obj, build, key=None):
    """The cached value for obj (key defaults to id(obj)), built once with build()."""
    key = id(obj) if key is None else key
    if key in cache:
        return cache[key]
    return remember(cache, obj, build(), key)
