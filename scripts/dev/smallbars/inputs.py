#!/usr/bin/env python3
"""Derivation job 8: the replay pad's inputs, named and hashed, so the registry results can be checked (research only).

    inputs.py manifest PAD [--out reports/runs/derive-small-bars/inputs_manifest.json]
        sha256 and size of every file the registered scorers read from the pad (stage6 frames, the league
        matchups of all four seasons, R2's wide seats, Stage 5's K/DEF rows) and job 5's spikes row pack,
        each with the command that rebuilds it.
    inputs.py fetch DIR
        rebuilds the 2023-26 league matchup files from the Sleeper API (config.json league id, then the
        previous_league_id chain), named as the shared cache names them.
    inputs.py check PAD [--manifest ...]
        compares a pad with the manifest (matchup files by parsed JSON, the rest by bytes); exits 1 on any
        difference. A rebuilt pad: link the fetched files into <pad>/cache, then check.
    inputs.py disposition
        appends, once, the job's disposition of the primaries whose recorded verdict said adopt but whose
        value is not wired (reports/derived_bars.md sections 3 and 4). Written under '<variant>:disposition',
        an unregistered key, so Registry.entry() still returns each primary's own result unchanged.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MANIFEST = ROOT / "reports" / "runs" / "derive-small-bars" / "inputs_manifest.json"
REGISTRY = ROOT / "reports" / "registry" / "derive_small_bars_20261229.jsonl"
PACK = ROOT / ".cache" / "research" / "keyrole" / "a_spike_rows.json.gz"

REBUILD = {
    "stage6": "python3 scripts/dev/stage6/cuts.py frame POS <blend-train .cache/blend/mat> <its wf dir> <out>  (POS RB, WR, TE)",
    "matchups": "python3 scripts/dev/smallbars/inputs.py fetch <dir>  (Sleeper /v1/league/<id>/matchups/<w>, w 1-17)",
    "r2": "python3 scripts/dev/r2/seats_wide.py --cache <pad>/cache --out <pad>/r2/seats.json  (pad.sh)",
    "stage5": "python3 scripts/dev/stage5/bars.py prep <pad>/stage5  (pad.sh)",
    "keyrole": "python3 scripts/dev/keyrole/a_spikes.py rows  (job 5's row pack)",
}


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _jsha(p: Path) -> str:
    """Content hash of a matchup file: the shared cache re-serialises Sleeper's bytes, so compare parsed JSON."""
    return hashlib.sha256(json.dumps(json.loads(p.read_text()), sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _key(k: str, p: Path) -> str:
    return _jsha(p) if k.startswith("matchups/") else _sha(p)


def _files(pad: Path) -> dict[str, Path]:
    out = {}
    for p in sorted((pad / "stage6").glob("cuts_*.npz")):
        out[f"stage6/{p.name}"] = p
    for p in sorted((pad / "cache").glob("sleeper_league_*_matchups_*.json")):
        out[f"matchups/{p.name}"] = p
    for rel in ("r2/seats.json", "stage5/kdef_rows.json"):
        if (pad / rel).exists():
            out[rel] = pad / rel
    if PACK.exists():
        out["keyrole/a_spike_rows.json.gz"] = PACK
    return out


def manifest(pad: Path, out: Path = MANIFEST) -> dict:
    files = {k: {"sha256": _key(k, p), "bytes": p.stat().st_size} for k, p in _files(pad).items()}
    m = {"made_at": datetime.now(timezone.utc).isoformat(), "rebuild": REBUILD, "files": files}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(m, indent=1, sort_keys=True) + "\n")
    return m


def _get(url: str):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=30) as r:
        return r.read()


def fetch(d: Path) -> list[Path]:
    d.mkdir(parents=True, exist_ok=True)
    lid = json.loads((ROOT / "config.json").read_text())["league_id"]
    out = []
    while lid:
        meta = json.loads(_get(f"https://api.sleeper.app/v1/league/{lid}"))
        for w in range(1, 18):
            body = _get(f"https://api.sleeper.app/v1/league/{lid}/matchups/{w}")
            if body.strip() in (b"[]", b"null"):
                continue
            p = d / f"sleeper_league_{lid}_matchups_{w}.json"
            p.write_bytes(body)
            out.append(p)
            time.sleep(0.25)
        lid = meta.get("previous_league_id")
    return out


def check(pad: Path, mpath: Path = MANIFEST) -> list[str]:
    want = json.loads(mpath.read_text())["files"]
    have = _files(pad)
    bad = [k for k in want if k not in have or _key(k, have[k]) != want[k]["sha256"]]
    return bad


DISPOSITIONS = [
    ("prune_week", "min_help_nested", {
        "disposition": "recorded adopt not used; stakes.MIN_HELP stays 0.005, HELD in scripts/derived_bars.py, owner card",
        "why": "The primary's outcome prices each drop at his later lineup points on a frozen roster (about 12 points a "
               "move), not the live DropCost floor (4th-best free agent); its 'never' (prune every this-week-only move) "
               "would switch every stream off. Under the live drop rule (diagnostic min_help_repl_drop) 'never' loses "
               "1.16 (z -2.57) and the optimum 0.03 rests on 20 moves in 17 team-seasons (under 30).",
        "caveat": "The diagnostics that show this were registered (16:19:18) after the primary was scored; this is a "
                  "post-hoc judgment of the scorer, stated as such, not a pre-registered rule.",
        "not_the_reason": "The 23 Dec 2026 'Switch all six on (Recommended)' binds the live DERIVED_R2 values; an entry "
                          "behind an OFF switch would not breach it. The reason is the scorer's drop cost.",
    }),
    ("later_value", "later_min_nested", {
        "disposition": "recorded adopt not used; stakes.LATER_MIN stays 0.5, HELD",
        "why": "As registered it sums every candidate row as its own move (22,104 units): 'not computable as a "
               "policy' (as_written_note). Its 2-SE adopt scores a quantity no live decision makes.",
    }),
    ("later_value_v2", "later_min_plan_step", {
        "disposition": "recorded adopt (sound path) not used; stakes.LATER_MIN stays 0.5, HELD",
        "why": "1.0 vs 0.5 changes 3 decisions in 3 team-seasons: under the 30 team-seasons the brief requires, so "
               "the data can't derive it. Registered after the v1 row table was seen.",
    }),
]


def disposition() -> int:
    lines = [json.loads(l) for l in REGISTRY.read_text().splitlines() if l.strip()]
    done = {(e["idea"], e["variant"]) for e in lines}
    n = 0
    with REGISTRY.open("a") as f:
        for idea, var, body in DISPOSITIONS:
            key = (idea, f"{var}:disposition")
            if key in done:
                continue
            res = next(e for e in lines if e.get("kind") == "result" and (e["idea"], e["variant"]) == (idea, var))
            e = {"kind": "disposition", "idea": idea, "variant": key[1], "of": var, "primary": True,
                 "result_at": res["at"], "at": datetime.now(timezone.utc).isoformat(), "result": body}
            f.write(json.dumps(e, sort_keys=True) + "\n")
            n += 1
    return n


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["manifest"]:
        m = manifest(Path(a[1]), Path(a[3]) if a[2:3] == ["--out"] else MANIFEST)
        print(f"{len(m['files'])} files hashed")
    elif a[:1] == ["fetch"]:
        print(f"{len(fetch(Path(a[1])))} matchup files")
    elif a[:1] == ["check"]:
        bad = check(Path(a[1]), Path(a[3]) if a[2:3] == ["--manifest"] else MANIFEST)
        print("check: " + ("PASS" if not bad else f"FAIL {len(bad)}: " + ", ".join(bad[:10])))
        sys.exit(1 if bad else 0)
    elif a[:1] == ["disposition"]:
        print(f"{disposition()} disposition lines appended")
    else:
        print(__doc__)
        sys.exit(2)
