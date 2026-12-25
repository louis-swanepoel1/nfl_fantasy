#!/usr/bin/env python3
"""guard_rows.py: a guarded change's finished-season rows with the change off, saved once as a small delta from the
packs with it on (reports/season_guard_arm.md, Layout; reports/season_guard.md 3.3). Offline, standard library.

    guard_rows.py delta OFF_PACKS ON_PACKS OUT_DIR POS[,POS...] [--first 2020 --last 2025]
    guard_rows.py apply ON_PACKS DELTA_DIR DEST [--first 2020 --last 2025]
    guard_rows.py check OFF_PACKS ON_PACKS DELTA_DIR [--first 2020 --last 2025]

OFF_PACKS and ON_PACKS hold rows_<season>.json.gz (matrix.pack's packs) built with the change off and on. `delta`
writes OUT_DIR/rows_delta_<season>.json.gz per season:

    {"version": 1, "season": s, "positions": [...], "rows": n, "changed": k,
     "delta": [[index, key, {"sub": {field: on - off}, "set": {field: off value}, "del": [field],
                              "order": [field, ...] only when the off row's field order differs}], ...]}

for every row of the named positions whose packed fields differ: a number as on minus off rounded to 3 places (as
matrix.pack rounds), used only where round(on - sub, 3) gives back the off value exactly; anything else (a field
on one side only, a non-numeric or an integer difference) explicitly. The key is splitr4/rows.py's (week, sleeper
id, position, name, team). `apply` gives back the off packs; `check` proves apply(on, delta) == off field for field
(the serialised row, so a signed zero and the field order count).
Refuses (SystemExit, nothing written) when the two packs hold different rows (count, order or key) or a row of
another position differs."""
import argparse
import gzip
import json
import sys
from pathlib import Path

VERSION = 1


def key(r):
    """splitr4/rows.py's row key."""
    return [int(r["week"]), str(r.get("sleeper_id") or ""), r.get("pos"), r.get("name"), r.get("team")]


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def load(packs, s):
    f = Path(packs) / f"rows_{s}.json.gz"
    if not f.exists():
        raise SystemExit(f"{f}: no pack")
    return json.loads(gzip.decompress(f.read_bytes()))


def row_delta(off: dict, on: dict) -> dict:
    """The change that turns the on row into the off row."""
    sub, put, drop = {}, {}, []
    for k in sorted(set(off) | set(on)):
        if k not in off:
            drop.append(k)
            continue
        vo, vn = off[k], on.get(k)
        if k in on and type(vo) is type(vn) and repr(vo) == repr(vn):     # repr: -0.0 is not 0.0
            continue
        if k in on and isinstance(vo, float) and _num(vn):
            d = round(vn - vo, 3)
            back = round(vn - d, 3)
            if repr(back) == repr(vo):
                sub[k] = d
                continue
        put[k] = vo
    return {n: v for n, v in (("sub", sub), ("set", put), ("del", drop)) if v}


def season_delta(off_rows: list, on_rows: list, pos, s=None) -> list:
    if len(off_rows) != len(on_rows):
        raise SystemExit(f"{s}: the packs hold different rows ({len(off_rows)} off, {len(on_rows)} on)")
    out = []
    for i, (a, b) in enumerate(zip(off_rows, on_rows)):
        if key(a) != key(b):
            raise SystemExit(f"{s} row {i}: the packs hold different rows ({key(a)} off, {key(b)} on)")
        d = row_delta(a, b)
        if not d:
            continue
        if a.get("pos") not in pos:
            raise SystemExit(f"{s} row {i} {key(a)}: a {a.get('pos')} row differs, outside {sorted(pos)}")
        if list(apply_rows([b], [[0, key(a), d]])[0]) != list(a):      # a field put back lands last: keep the order
            d["order"] = list(a)
        out.append([i, key(a), d])
    return out


def apply_rows(on_rows: list, delta: list) -> list:
    rows = [dict(r) for r in on_rows]
    for i, k, d in delta:
        if i >= len(rows) or key(rows[i]) != k:
            raise SystemExit(f"row {i}: the delta's key {k} is not the pack's ({key(rows[i]) if i < len(rows) else None})")
        r = rows[i]
        for f, v in d.get("sub", {}).items():
            r[f] = round(r[f] - v, 3)
        for f, v in d.get("set", {}).items():
            r[f] = v
        for f in d.get("del", []):
            r.pop(f, None)
        if "order" in d:
            rows[i] = {f: r[f] for f in d["order"]}
    return rows


def _text(r) -> str:
    return json.dumps(r, separators=(",", ":"))


def _write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode(), 9, mtime=0))
    tmp.replace(path)


def delta(off_packs, on_packs, out_dir, pos, first=2020, last=2025) -> dict:
    pos = tuple(pos)
    plan = {}
    for s in range(first, last + 1):            # every season checked before anything is written
        a, b = load(off_packs, s), load(on_packs, s)
        plan[s] = {"version": VERSION, "season": s, "positions": sorted(pos), "rows": len(b),
                   "delta": season_delta(a, b, pos, s)}
        plan[s]["changed"] = len(plan[s]["delta"])
    for s, body in plan.items():
        _write(Path(out_dir) / f"rows_delta_{s}.json.gz", body)
    return {s: {"rows": v["rows"], "changed": v["changed"]} for s, v in plan.items()}


def load_delta(delta_dir, s) -> dict:
    f = Path(delta_dir) / f"rows_delta_{s}.json.gz"
    if not f.exists():
        raise SystemExit(f"{f}: no delta")
    d = json.loads(gzip.decompress(f.read_bytes()))
    if d.get("version") != VERSION or d.get("season") != s:
        raise SystemExit(f"{f}: version/season mismatch")
    return d


def apply(on_packs, delta_dir, dest, first=2020, last=2025) -> dict:
    out = {}
    for s in range(first, last + 1):
        on = load(on_packs, s)
        d = load_delta(delta_dir, s)
        if d["rows"] != len(on):
            raise SystemExit(f"{s}: the delta was made on {d['rows']} rows, the pack holds {len(on)}")
        out[s] = apply_rows(on, d["delta"])
    for s, rows in out.items():
        _write(Path(dest) / f"rows_{s}.json.gz", rows)
    return {s: len(r) for s, r in out.items()}


def check(off_packs, on_packs, delta_dir, first=2020, last=2025) -> dict:
    rep, ok = {}, True
    for s in range(first, last + 1):
        off, on = load(off_packs, s), load(on_packs, s)
        d = load_delta(delta_dir, s)
        back = apply_rows(on, d["delta"])
        same = len(back) == len(off) and all(_text(x) == _text(y) for x, y in zip(back, off))   # field order too
        fields = sum(len(c.get("sub", {})) + len(c.get("set", {})) + len(c.get("del", [])) for _, _, c in d["delta"])
        rep[s] = {"rows": len(on), "rows_changed": len(d["delta"]), "fields_changed": fields, "equal": same}
        ok &= same
        print(s, rep[s], flush=True)
    rep["all_equal"] = ok
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("delta")
    for n in ("off", "on", "out", "pos"):
        d.add_argument(n)
    a = sub.add_parser("apply")
    for n in ("on", "delta", "dest"):
        a.add_argument(n)
    c = sub.add_parser("check")
    for n in ("off", "on", "delta"):
        c.add_argument(n)
    for p in (d, a, c):
        p.add_argument("--first", type=int, default=2020)
        p.add_argument("--last", type=int, default=2025)
    x = ap.parse_args(argv)
    if x.cmd == "delta":
        print(json.dumps(delta(x.off, x.on, x.out, x.pos.split(","), x.first, x.last)))
        return 0
    if x.cmd == "apply":
        print(json.dumps(apply(x.on, x.delta, x.dest, x.first, x.last)))
        return 0
    return 0 if check(x.off, x.on, x.delta, x.first, x.last)["all_equal"] else 1


if __name__ == "__main__":
    sys.exit(main())
