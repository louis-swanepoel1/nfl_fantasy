"""Write what the label rule changes (rows rebuilt from raw data, old -> hbx) into data/training and
into a copy of the snapshot's 2026 row cache. apply.py W CACHE_COPY"""
import gzip, json, os, sys, csv
from pathlib import Path
W, cache = Path(sys.argv[1]), Path(sys.argv[2])
VAR = sys.argv[3] if len(sys.argv) > 3 else "hbx"
ROOT = Path(sys.argv[4]) if len(sys.argv) > 4 else Path(".")
sys.path.insert(0, "scripts")
import matrix as M
key = lambda r: (r["season"], r["week"], r.get("sleeper_id") or (r.get("name"), r.get("team")), r["pos"])
def changes(s):
    A = {key(r): r for r in json.load(open(W / "rows" / f"old_{s}.json"))}
    B = {key(r): r for r in json.load(open(W / "rows" / f"{VAR}_{s}.json"))}
    return {k: (None if k not in B else {f: B[k].get(f) for f in set(ra) | set(B[k]) if ra.get(f) != B[k].get(f)}) for k, ra in A.items()
            if k not in B or any(ra.get(f) != B[k].get(f) for f in set(ra) | set(B[k]))}
for s in range(2020, 2026):
    p = ROOT / "data" / "training" / f"rows_{s}.json.gz"
    rows = json.loads(gzip.decompress(p.read_bytes())); ch = changes(s); out = []; n = g = nf = 0
    for r in rows:
        c = ch.get(key(r), {})
        if c is None:
            g += 1; continue
        c = {f: v for f, v in c.items() if f in M.PACK_KEYS}
        for f, v in c.items():
            v = round(v, 3) if isinstance(v, float) else v
            if v is None: r.pop(f, None)
            elif r.get(f) != v: r[f] = v; nf += 1
        n += bool(c); out.append(r)
    p.write_bytes(gzip.compress(json.dumps(out, separators=(",", ":")).encode(), 9))
    print(f"data/training/rows_{s}: {len(rows)} rows, {n} patched ({nf} values), {g} removed")
ch = changes(2026); n = g = 0
for w in range(2, 13):
    p = cache / f"matrix_rows_2026_{w:02d}.json"; st = p.stat(); rows = json.loads(p.read_text()); out = []
    for r in rows:
        c = ch.get(key(r), {})
        if c is None:
            g += 1; continue
        r.update(c); n += bool(c); out.append(r)
    p.write_text(json.dumps(out)); os.utime(p, (st.st_atime, st.st_mtime))
print(f"2026 row cache copy (weeks 2-12): {n} patched, {g} removed")
