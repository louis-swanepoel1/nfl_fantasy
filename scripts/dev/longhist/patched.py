"""The protocol module the wide window's verdicts go through (standard library).

    import patched; P = patched.load()

load() returns scripts/protocol.py itself: its verdict() accepts `pooled_only` (the patch landed on
claude/longer-history, idea qkd_window; tests/test_longer_history_protocol.py checks load() is protocol). Given
another protocol_path without it, a copy with reports/longer_history_protocol.patch applied in a temp dir,
imported as `protocol_longhist`. If the patch no longer applies (protocol.py changed under it) it raises
RuntimeError("... regenerate the patch ..."). Never edits scripts/protocol.py.
"""
from __future__ import annotations

import importlib.util
import inspect
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PATCH = ROOT / "reports" / "longer_history_protocol.patch"
_CACHE: dict = {}


def has_pooled_only(mod) -> bool:
    return "pooled_only" in inspect.signature(mod.verdict).parameters


def load(protocol_path: Path | None = None, patch: Path | None = None):
    src = Path(protocol_path or ROOT / "scripts" / "protocol.py")
    patch = Path(patch or PATCH)
    key = (str(src), str(patch))
    if key in _CACHE:
        return _CACHE[key]
    if protocol_path is None:
        sys.path.insert(0, str(ROOT / "scripts")) if str(ROOT / "scripts") not in sys.path else None
        import protocol as real
        if has_pooled_only(real):
            _CACHE[key] = real
            return real
    tmp = Path(tempfile.mkdtemp(prefix="longhist_protocol_"))
    (tmp / "scripts").mkdir()
    shutil.copy2(src, tmp / "scripts" / "protocol.py")
    r = subprocess.run(["git", "apply", str(patch)], cwd=tmp, capture_output=True, text=True)
    if r.returncode != 0:
        shutil.rmtree(tmp, ignore_errors=True)
        raise RuntimeError(f"{patch.name} does not apply to {src}: regenerate the patch ({r.stderr.strip()[:200]})")
    spec = importlib.util.spec_from_file_location("protocol_longhist", tmp / "scripts" / "protocol.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not has_pooled_only(mod):
        raise RuntimeError(f"{patch.name} applied but verdict() has no pooled_only: regenerate the patch")
    _CACHE[key] = mod
    return mod
