"""Skip a test that reads a private asset (scripts/assets.py MANIFEST) when it isn't there, with the reason, instead of
failing. Tests that build their own fixtures never need this. With the assets in place every test runs as before.

    from assets_skip import needs_assets
    @needs_assets("data/returns_params.json")    # these files (repo-relative); no argument: every expected asset
    class TestTheRealTable(unittest.TestCase): ...

    LIVE = load_or_none(sim.TUNED_PATH)          # a module-level read that must not break the import
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import assets  # noqa: E402

REASON = "private assets not fetched: run scripts/assets.py fetch"


def have(*paths) -> bool:
    """True when every named asset (repo-relative file or folder; folders must be non-empty) is there; no
    argument: every expected asset (assets.present)."""
    if not paths:
        return assets.present(ROOT)
    for p in paths:
        f = ROOT / p
        if f.is_dir():
            if not any(f.iterdir()):
                return False
        elif not f.is_file():
            return False
    return True


def needs_assets(*paths):
    """unittest.skipUnless(have(*paths), REASON) naming what is missing; for a class or a method."""
    missing = [p for p in paths if not have(p)] if paths else assets.missing(ROOT)
    return unittest.skipUnless(not missing, f"{REASON} ({', '.join(missing)})" if missing else REASON)


def load_or_none(path):
    """json of an asset file read at import time, or None when it isn't there (the tests reading it skip)."""
    try:
        return json.loads(Path(path).read_text())
    except OSError:
        return None
