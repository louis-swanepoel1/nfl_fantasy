"""Reviewer scratch: rebuild matrix.week_rows for a few weeks with SPLIT off (base) and on (own, as served),
add own_model fields on each, and report every field that differs. Run with PYTHONHASHSEED=0."""
import copy, json, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import features as F, matrix as MX, own_model as OM, own_model_eval as E
import research_noninjury_reasons as R

WEEKS = [tuple(map(int, a.split(":"))) for a in sys.argv[1:]] or [(2025, 9), (2026, 12)]
U = R.universe()
hist = E.history_from_cache()
ids = E.sleeper_to_gsis()
gs = lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or "")
for s, w in WEEKS:
    side = {}
    for name, split in (("base", False), ("own", True)):
        F.PlayProbability.SPLIT = split
        U._pplay.clear()
        rows = MX.week_rows(U, s, w)
        OM.add_fields(rows, hist, gs)
        side[name] = rows
    key = lambda r: (r["pos"], r.get("gsis") or r.get("sleeper_id") or r.get("team"), r.get("name"))
    a = {key(r): r for r in side["base"]}; b = {key(r): r for r in side["own"]}
    diff, roles_bad, ex = defaultdict(int), 0, []
    for k in set(a) | set(b):
        ra, rb = a.get(k), b.get(k)
        if ra is None or rb is None:
            diff["_row_missing"] += 1; continue
        for f in set(ra) | set(rb):
            x, y = ra.get(f), rb.get(f)
            if x != y and not (isinstance(x, float) and isinstance(y, float) and abs(x - y) < 1e-12):
                diff[f] += 1
                if f == "p_play" and len(ex) < 6:
                    ex.append((rb.get("name"), rb.get("status"), rb.get("practice"), x, y))
        if rb.get("p_play_roles") != ra.get("p_play"):
            roles_bad += 1
    print(f"{s} W{w}: rows {len(a)}/{len(b)} fields differing {dict(diff)} p_play_roles!=base p_play: {roles_bad}")
    for e in ex:
        print("   ", e)
    bad = [(rb["pos"], rb.get("p_play_roles"), a[k].get("p_play")) for k, rb in b.items() if rb.get("p_play_roles") != a[k].get("p_play")]
    print("   roles mismatches by pos:", sorted({x[0] for x in bad}), bad[:3])
    print("   QB/skill mismatches:", [x for x in bad if x[0] not in ("K", "DEF")][:5])
