"""The QB in-doubt cut: durable inputs for run.py, board.py and mkjson.py. Standard library; research only.

    python3 scripts/dev/qbdoubt/inputs.py                     # rebuild the large files, check every sha256
    python3 scripts/dev/qbdoubt/inputs.py pack DIR [DIR ...]   # rebuild league_inputs.json.gz from league folders
    python3 scripts/dev/qbdoubt/inputs.py pack --fetch         # the same from Sleeper's read-only API (/v1)

Committed, in reports/qb_in_doubt_cut/ (small):
  frame.json.gz        the round-1 frame (scripts/dev/qbkcalib/frame.py on the shared cache), gzip -9, no name/time;
  league_inputs.json.gz  roster_positions of the four league seasons and, per season and week, each matchup's
                       roster_id and players (the only fields run.py's auto-sub replay reads);
  board_flags.json     board.py's QB asterisk counts on the 12 saved boards;
  inputs.json          the sha256 of each input (and of the cache's matrix_rows_2026_02..15.json, concatenated),
                       checked here and recorded by run.py.
Rebuilt, in .cache/research/qbdoubt/ (large or private, never committed):
  frame.json           scripts/dev/qbkcalib/frame.py .cache <that folder>; must match the committed frame's sha256,
                       else run.py keeps scoring the committed one (the cache has moved on) and this says so;
  ledger_2026_week_16.json  the private ledger's full board, `git cat-file blob <blob>` (else
                       `git show origin/ledger:2026/week_16.json`), checked against its sha256.
Exit status 1 when a committed file or the ledger file does not match its recorded sha256.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DUR = ROOT / "reports" / "qb_in_doubt_cut"
BIG = ROOT / ".cache" / "research" / "qbdoubt"
INPUTS = DUR / "inputs.json"
FRAME_GZ = DUR / "frame.json.gz"
LEAGUE = DUR / "league_inputs.json.gz"
FLAGS = DUR / "board_flags.json"
FRAME = BIG / "frame.json"
LEDGER = BIG / "ledger_2026_week_16.json"
# NOTE: the ledger moved to the private repo louis-swanepoel1/nfl_fantasy_ledger (29 Dec 2026): fetch it as ledger/ledger (scripts/ledger.py fetch_command) and pass that ref for origin/ledger
LEDGER_REF = "origin/ledger:2026/week_16.json"
LEDGER_BLOB = "5ca0c6b5bb955ff97e2cc78a2d6d5e141b3a9031"
# season -> (league id, the weeks the round-1 replay could read: 2023-25 sim_matchups 2-14, 2026 matchups 2-15)
SEASONS = {2023: ("989901107994345472", range(2, 15)), 2024: ("1049438427567071232", range(2, 15)),
           2025: ("1180793812712361984", range(2, 15)), 2026: ("1313900125680054272", range(2, 16))}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def rel(p) -> str:
    """A path as written into any output: repo-relative when under the repo (the .cache link is not resolved)."""
    p = Path(p)
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return str(p)


def read_json(p: Path):
    b = p.read_bytes()
    return json.loads(gzip.decompress(b) if p.suffix == ".gz" else b)


def frame_path(given=None) -> Path:
    """The frame run.py and board.py score: an explicit file, else the committed round-1 frame, else the rebuilt one."""
    for p in ([Path(given)] if given else []) + [FRAME_GZ, FRAME]:
        if p.exists():
            return p
    raise SystemExit("no frame: run scripts/dev/qbdoubt/inputs.py")


def frame_sha(p: Path) -> str:
    """sha256 of the frame's json text (the gzip is decompressed first), so both copies read the same value."""
    b = p.read_bytes()
    return sha(gzip.decompress(b) if p.suffix == ".gz" else b)


def pack(dirs=None, fetch=False) -> bytes:
    leagues, matchups = {}, {}
    for season, (lid, weeks) in SEASONS.items():
        if fetch:
            get = lambda u: json.loads(urllib.request.urlopen(f"https://api.sleeper.app/v1/{u}", timeout=30).read())  # noqa: E731
            lg = get(f"league/{lid}")
            ms = {w: get(f"league/{lid}/matchups/{w}") for w in weeks}
        else:
            def find(*names):
                for d in dirs:
                    for n in names:
                        if (Path(d) / n).exists():
                            return json.loads((Path(d) / n).read_text())
                return None
            lg = find(f"sim_league_{lid}.json", f"sleeper_league_{lid}.json", f"league_{lid}.json")
            ms = {w: find(f"sleeper_league_{lid}_matchups_{w}.json", f"sim_matchups_{season}_{w}.json") for w in weeks}
        leagues[lid] = {"season": season, "roster_positions": lg["roster_positions"]}
        matchups[str(season)] = {str(w): [{"roster_id": m["roster_id"], "players": [str(x) for x in (m.get("players") or [])]}
                                          for m in sorted(v, key=lambda m: m["roster_id"])]
                                 for w, v in ms.items() if v}
    doc = {"note": "roster_positions and matchup roster_id/players only; see README.md", "leagues": leagues, "matchups": matchups}
    return gzip.compress(json.dumps(doc, sort_keys=True, separators=(",", ":")).encode(), 9, mtime=0)


def main():
    args = sys.argv[1:]
    if args and args[0] == "pack":
        b = pack(args[1:], fetch="--fetch" in args)
        old = LEAGUE.read_bytes() if LEAGUE.exists() else None
        LEAGUE.parent.mkdir(parents=True, exist_ok=True)
        LEAGUE.write_bytes(b)
        print(rel(LEAGUE), sha(b), "unchanged" if old == b else "written")
        return
    doc = json.loads(INPUTS.read_text())
    rec = doc["sha256"]
    bad = []
    for name in ("frame.json.gz", "league_inputs.json.gz", "board_flags.json"):
        got = sha((DUR / name).read_bytes())
        ok = got == rec[name]
        bad += [] if ok else [name]
        print(f"{'ok ' if ok else 'BAD'} reports/qb_in_doubt_cut/{name} {got}")
    # the frame, rebuilt from the shared cache
    BIG.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(ROOT / "scripts" / "dev" / "qbkcalib" / "frame.py"), str(ROOT / ".cache"), str(BIG)],
                   check=True, stdout=subprocess.DEVNULL)
    got = frame_sha(FRAME)
    same = got == rec["frame.json"]
    print(f"{'ok ' if same else 'MOVED'} {rel(FRAME)} {got}" + ("" if same else
          f" (the cache has moved on from the round-1 frame {rec['frame.json']}; run.py scores {rel(FRAME_GZ)})"))
    # the ledger week file (private: never committed)
    b = None
    for cmd in (["git", "cat-file", "blob", LEDGER_BLOB], ["git", "show", LEDGER_REF]):
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True)
        if r.returncode == 0 and sha(r.stdout) == rec["ledger_2026_week_16.json"]:
            b = r.stdout
            break
    if b is None and LEDGER.exists() and sha(LEDGER.read_bytes()) == rec["ledger_2026_week_16.json"]:
        b = LEDGER.read_bytes()
    if b is None:
        bad.append("ledger_2026_week_16.json")
        print(f"BAD {rel(LEDGER)}: neither `git cat-file blob {LEDGER_BLOB}` nor `git show {LEDGER_REF}` gives sha256 "
              f"{rec['ledger_2026_week_16.json']} (git fetch origin ledger)")
    else:
        LEDGER.write_bytes(b)
        print(f"ok  {rel(LEDGER)} {sha(b)}")
    # the 2026 RB/WR/TE/K rows run.py reads through the shared cache (a warning only: the cache is shared)
    mx = doc["matrix_rows_2026"]
    h, w = hashlib.sha256(), 2
    while (ROOT / ".cache" / f"matrix_rows_2026_{w:02d}.json").exists():
        h.update((ROOT / ".cache" / f"matrix_rows_2026_{w:02d}.json").read_bytes())
        w += 1
    weeks = list(range(2, w))
    same = weeks == mx["weeks"] and h.hexdigest() == mx["sha256"]
    print(f"{'ok ' if same else 'MOVED'} .cache/matrix_rows_2026 weeks {weeks[0] if weeks else '-'}-{weeks[-1] if weeks else '-'} {h.hexdigest()}"
          + ("" if same else f" (round 1: weeks {mx['weeks'][0]}-{mx['weeks'][-1]} {mx['sha256']}; the auto-sub replay may differ)"))
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
