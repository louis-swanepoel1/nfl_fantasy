"""Write data/returns_params.json "lam" from the committed event pack (standard library; key role round 3).

The two returns gates (returns.LEAD, returns.INFLATED) are on from 29 Dec 2026 (owner, option card, job 5: "Just these
two (Recommended)"). They choose which return events returns_fit.fit_lam learns from, so lam is refitted on the events
the gates choose, on all the data we have (owner, 22 Dec 2026: every number derived from data): the file's own
current season (2026) and `before` week (12).

    python3 scripts/dev/keyrole/write_lam.py            # fit on the pack, replace ONLY "lam" in the data file
    python3 scripts/dev/keyrole/write_lam.py --check    # exit 1 unless the file's lam equals the fit on the pack
    python3 scripts/dev/keyrole/write_lam.py --rebuild DIR   # rebuild the pack from the shared .cache, gates on

The pack (scripts/dev/keyrole/lam_events.json.gz) holds the return events of returns_fit.all_rows rebuilt with
derived_keyrole.ON forced True, fields exactly as returns_fit writes them. It is already gated, so the default and
--check modes give the same lam whatever derived_keyrole.ON says in the tree. --rebuild sets RET_CACHE to DIR (a
scratch folder, never the shared .cache: returns_fit writes its own ret_rows.json there), forces ON True, calls
returns_fit.all_rows(rebuild=True) and writes the events to the pack (round 3 built it from round 2's rebuild:
6,275 absence rows, 1,234 return events, 2020-26). Deterministic: no seeds, one run.
"""
from __future__ import annotations

import gzip
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PACK = Path(__file__).resolve().parent / "lam_events.json.gz"
PARAMS = ROOT / "data" / "returns_params.json"
sys.path.insert(0, str(ROOT / "scripts"))


def load_events(pack: Path = PACK) -> list[dict]:
    with gzip.open(pack, "rt") as f:
        return json.load(f)["events"]


def fit(events: list[dict] | None = None, params: dict | None = None) -> dict:
    """returns_fit.fit_lam on the pack's events at the data file's own current season and before week."""
    import returns_fit as RF
    p = params if params is not None else json.loads(PARAMS.read_text())
    return RF.fit_lam(load_events() if events is None else events, p["current"], p["before"])


def replaced(text: str, lam: dict) -> str:
    """The data file's text with only the "lam" value replaced (compact, as returns_fit writes it)."""
    old = json.loads(text)
    start = text.index('"lam":{', 0) + len('"lam":')
    end = start + len(json.dumps(old["lam"], separators=(",", ":")))
    assert json.loads(text[start:end]) == old["lam"], "lam is not written compactly in the data file"
    out = text[:start] + json.dumps(lam, separators=(",", ":")) + text[end:]
    new = json.loads(out)
    assert list(new) == list(old), "key order changed"
    assert all(new[k] == old[k] for k in old if k != "lam"), "a key other than lam changed"
    assert new["lam"] == lam
    return out


def rebuild(scratch: str) -> int:
    os.environ["RET_CACHE"] = str(Path(scratch).resolve())
    Path(scratch).mkdir(parents=True, exist_ok=True)
    import derived_keyrole
    derived_keyrole.ON = True                                  # the two gates choose the events
    import returns_fit as RF
    assert RF.OWN != RF.CACHE, "RET_CACHE must point at a scratch folder"
    rows, events = RF.all_rows(rebuild=True)
    with gzip.GzipFile(PACK, "wb", mtime=0) as f:
        f.write(json.dumps({"events": events}, separators=(",", ":")).encode())
    print(f"{len(rows)} absence rows, {len(events)} return events -> {PACK}")
    return 0


def main(argv: list[str]) -> int:
    if "--rebuild" in argv:
        return rebuild(argv[argv.index("--rebuild") + 1])
    text = PARAMS.read_text()
    lam = fit(params=json.loads(text))
    if "--check" in argv:
        ok = json.loads(text)["lam"] == lam
        print("lam matches the pack" if ok else f"lam differs from the fit on the pack: {json.dumps(lam)}")
        return 0 if ok else 1
    PARAMS.write_text(replaced(text, lam))
    sys.path.insert(0, str(ROOT / "scripts"))
    import assets
    assets.note_written(PARAMS)
    print(json.dumps(lam))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
