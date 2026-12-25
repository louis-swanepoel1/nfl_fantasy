#!/usr/bin/env python3
"""rows.py: the champion's rows under rule 1's share split by games (reports/share_split_r4_rebuild.md). Offline,
standard library.

    rows.py compose OFF_CACHE ON_CACHE DEST_ROOT POS[,POS...] PACKS_DIR [PACK_POS[,PACK_POS...]]

OFF_CACHE and ON_CACHE hold matrix_rows_<season>_<ww>.json for every season, regenerated from the same raw files by
`matrix.py build` with model.SHARE_SPLIT_TUNED off and on (on for RB, WR and TE). POS are the positions the arm's
switch covers; PACK_POS (default POS) are the positions still to move in PACKS_DIR's packs:
  current season   DEST_ROOT/.cache/matrix_rows_<current>_<ww>.json = the on row at POS, the off row elsewhere (the
                   rows a build writes with the switch on for those positions; whole rows from the regenerations, so
                   every position in POS, moved before or not)
  finished seasons DEST_ROOT/data/training/rows_<season>.json.gz = the given pack with, on each row of PACK_POS only,
                   every packed number that differs between the two regenerations moved by (on - off),
                   rounded as matrix.pack rounds. A field the pack lacks takes the on value. Nothing else in the pack
                   changes, so the pack keeps the values it was built with (a regeneration from today's raw files
                   does not reproduce them field for field; the control line prints how far `vol` is).
PACKS_DIR holds packs in which PACK_POS have not been moved yet: the move is applied once per position. On 23 Dec 2026
that was the packs from before the split, all of POS moved (WR, TE); for RB on 25 Dec 2026 it is a copy of the packs
that already carry WR/TE's move, composed with POS = WR,TE,RB and PACK_POS = RB, so WR/TE pack rows are left
byte for byte and RB rows move once. The tool refuses the tree's own data/training (a second move would double it). The champion's own fields (om_*) are never moved: the champion's rows drop and rebuild them (fsg/champ.py)."""
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))


def key(r):
    return (int(r["week"]), str(r.get("sleeper_id") or ""), r.get("pos"), r.get("name"), r.get("team"))


def load_weeks(cache, s):
    out = {}
    for w in range(2, 19):
        f = Path(cache) / f"matrix_rows_{s}_{w:02d}.json"
        if f.exists():
            out[w] = json.loads(f.read_text())
    return out


def compose(off, on, dest, pos, packs, pack_pos=None, first=2020, last=2025, current=2026, pack_keys=None):
    pack_pos = tuple(pos) if pack_pos is None else tuple(pack_pos)
    assert set(pack_pos) <= set(pos), f"positions to move in the packs {pack_pos} must be among the switch's {pos}"
    print(f"current season rows on at {','.join(pos)}; packs moved at {','.join(pack_pos)} only", flush=True)
    if pack_keys is None:
        import matrix
        pack_keys = matrix.PACK_KEYS
    dest = Path(dest)
    moved, rep = Counter(), {}
    # the current season: whole rows
    a, b = load_weeks(off, current), load_weeks(on, current)
    assert sorted(a) == sorted(b) and a, f"{current}: the two caches hold different weeks"
    (dest / ".cache").mkdir(parents=True, exist_ok=True)
    for w in sorted(a):
        ko = [key(r) for r in a[w]]
        assert ko == [key(r) for r in b[w]], f"{current} W{w}: the two regenerations hold different rows"
        rows = [rb if ra.get("pos") in pos else ra for ra, rb in zip(a[w], b[w])]
        moved[f"{current} rows taken from on"] += sum(1 for ra, rb in zip(a[w], b[w]) if ra.get("pos") in pos and ra != rb)
        (dest / ".cache" / f"matrix_rows_{current}_{w:02d}.json").write_text(json.dumps(rows))
    # finished seasons: the pack, moved by (on - off)
    for s in range(first, last + 1):
        src = Path(packs) / f"rows_{s}.json.gz"
        if Path(packs).resolve() == (ROOT / "data" / "training").resolve():
            raise SystemExit("PACKS_DIR is this tree's data/training: give the packs from before the split (a second move would double it)")
        packed = json.loads(gzip.decompress(src.read_bytes()))
        a, b = load_weeks(off, s), load_weeks(on, s)
        ia = {key(r): r for w in a for r in a[w]}
        ib = {key(r): r for w in b for r in b[w]}
        n_hit = n_row = 0
        ctl, hit_ids = [], set()
        for r in packed:
            if r.get("pos") not in pack_pos:
                continue
            ra, rb = ia.get(key(r)), ib.get(key(r))
            if ra is None or rb is None:
                moved[f"{s} pack rows with no regenerated row"] += 1
                continue
            n_row += 1
            if isinstance(r.get("vol"), (int, float)) and isinstance(ra.get("vol"), (int, float)):
                ctl.append(abs(r["vol"] - ra["vol"]))
            hit = False
            for k in pack_keys:
                if k.startswith("om_"):
                    continue
                va, vb = ra.get(k), rb.get(k)
                if isinstance(va, bool) or isinstance(vb, bool) or va == vb:
                    continue
                if isinstance(va, (int, float)) and isinstance(vb, (int, float)):
                    if abs(vb - va) < 5e-4:
                        continue
                    r[k] = round((r[k] if isinstance(r.get(k), (int, float)) else va) + (vb - va), 3)
                elif vb is not None and va is None and isinstance(vb, (int, float)):
                    r[k] = round(vb, 3)
                else:
                    moved[f"non-numeric difference in {k} (left)"] += 1
                    continue
                moved[k] += 1
                hit = True
            n_hit += hit
            if hit:
                hit_ids.add(id(r))
        # control: every row outside PACK_POS is the source pack's row unchanged
        src_rows = json.loads(gzip.decompress(src.read_bytes()))
        assert len(src_rows) == len(packed)
        other_changed = Counter(r.get("pos") for r, r0 in zip(packed, src_rows) if r.get("pos") not in pack_pos and r != r0)
        out = dest / "data" / "training" / f"rows_{s}.json.gz"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(gzip.compress(json.dumps(packed, separators=(",", ":")).encode(), 9, mtime=0))
        ctl.sort()
        rep[s] = {"rows": n_row, "moved": n_hit, "moved_by_pos": dict(Counter(r.get("pos") for r in packed
                                                                               if r.get("pos") in pack_pos and id(r) in hit_ids)),
                  "rows_changed_outside_pack_pos": sum(other_changed.values()),
                  "vol_pack_v_off_median": ctl[len(ctl) // 2] if ctl else None,
                  "vol_pack_v_off_p95": ctl[int(0.95 * len(ctl))] if ctl else None}
        print(s, rep[s], flush=True)
    print("fields moved:", dict(moved))
    return {"seasons": rep, "moved": dict(moved)}


if __name__ == "__main__":
    a = sys.argv[1:]
    assert a[0] == "compose"
    compose(a[1], a[2], a[3], tuple(a[4].split(",")), a[5], tuple(a[6].split(",")) if len(a) > 6 and a[6] else None)
