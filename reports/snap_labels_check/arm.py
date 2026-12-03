"""One arm of the full check: committed rows (+ the snapshot's 2026 rows), patched with what the label
rule changes in rows rebuilt from raw data (old -> VARIANT), own_model fields recomputed from a history
that reads snaps by the same rule, own_model walked rolling origin.  arm.py NAME VARIANT CACHE W"""
import json, sys, time
from collections import defaultdict
from pathlib import Path
name, variant, cache, W = sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
sys.dont_write_bytecode = True
sys.path.insert(0, "scripts")
import sources
sources.CACHE = cache
RULES = {"old": lambda l: l in sources.PLAYER_POSITIONS, "hb": lambda l: l in sources.SNAP_POSITIONS, "hbx": sources.snap_label_kept, "none": sources.snap_label_kept, "nonehb": lambda l: l in sources.SNAP_POSITIONS}
sources.snap_label_kept = RULES[variant]
import numpy as np
import calibrate as C, own_model as OM, own_model_eval as E
assert E.CACHE == cache and C.CACHE == cache
if len(sys.argv) > 5: C.ROOT = Path(sys.argv[5])
t = time.time()
rows = C.load_rows()
key = lambda r: (r["season"], r["week"], r.get("sleeper_id") or (r.get("name"), r.get("team")), r["pos"])
base = {key(r): r for r in rows}
print('duplicate keys', len(rows) - len(base))
st = defaultdict(int)
gone = np.zeros(len(rows), bool); idx = {key(r): i for i, r in enumerate(rows)}
if variant in ("hb", "hbx"):
    for s in range(2020, 2027):
        A = {key(r): r for r in json.load(open(W / "rows" / f"old_{s}.json"))}
        B = {key(r): r for r in json.load(open(W / "rows" / f"{variant}_{s}.json"))}
        for k, ra in A.items():
            if k not in base:
                st["rebuilt row not in committed"] += 1; continue
            rb = B.get(k)
            if rb is None:
                gone[idx[k]] = True; base[k]["played"] = False; st["gone"] += 1; continue
            ch = [f for f in set(ra) | set(rb) if ra.get(f) != rb.get(f) and not isinstance(rb.get(f), (dict, list))]
            for f in ch:
                base[k][f] = rb.get(f)
            st["patched rows"] += bool(ch)
hist = E.history_from_cache(); ids = E.sleeper_to_gsis()
by_sw = defaultdict(list)
for r in rows:
    by_sw[(r["season"], r["week"])].append(r)
for (s, w), rs in sorted(by_sw.items()):
    OM.add_fields(rs, hist, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
D = C.Data(rows, C.opponents()); cols = E.Cols(D)
pred = E.walk(D, cols, lambda p: OM.FEATURES[p])
feats = sorted({n for p in OM.FEATURES for n in OM.FEATURES[p]})
chk = np.zeros(D.n)
for i, n in enumerate(feats):
    use = np.array([n in OM.FEATURES.get(p, ()) for p in D.pos])
    chk += np.where(use, np.nan_to_num(cols.col(n)) * (1 + 0.37 * i), 0.0)
show = {n: cols.col(n) for n in ("snap4", "om_b_snap_step", "om_b_snap_jump", "om_shr", "vol") if n in feats or n == "vol"}
np.savez(W / "arms" / f"{name}.npz", pred=pred, chk=chk, gone=gone, graded=D.graded, **show)
json.dump([list(map(str, key(r))) for r in rows], open(W / "arms" / f"{name}_keys.json", "w"))
print(name, variant, dict(st), f"rows {D.n} graded {int(D.graded.sum())} ({time.time() - t:.0f}s)", flush=True)
