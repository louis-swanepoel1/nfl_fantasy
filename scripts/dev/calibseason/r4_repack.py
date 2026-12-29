"""Calib-season round 4, task 1, step 3: derived_qbstat on -> the stored QB row field qb_own re-made.

    $P scripts/dev/calibseason/r4_repack.py overlay   # .cache/qbstat_own/<stamp>.json from the harness's 2027-value files
    $P scripts/dev/calibseason/r4_repack.py packs     # data/training/rows_2020-25 qb_own on QB rows; column diff
    $P scripts/dev/calibseason/r4_repack.py parity    # Base QB served walk with ON = the harness's joint_fixed arm

The 2020-25 packs (committed) carry the switched-on qb_own (rounded as matrix.pack rounds). The 2026 weeks and the
wide window's 2012-20 rows live in the shared .cache (a symlink other worktrees read with the switch off), so they
are not rewritten in place: own_model_eval reads them through derived_qbstat.overlay(), keyed on the switch's
state (the same values the harness re-made: scripts/dev/qbstat/walk.py Remaker). Live builds re-make a cached
week whose QB rows carry another stamp (matrix.cached_rows). Writes QBSTAT_OUT/res_r4_repack.json, res_r4_parity.json.
"""
from __future__ import annotations

import gzip
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "qbstat"))
import walk as W  # noqa: E402
import derived_qbstat as DQ  # noqa: E402

FIX = {"qb_proj.K_GAMES": 3, "qb_proj.CAL_SEASONS": 8, "qb_proj.K_DEF": 12800, "qb_proj.SEASON_WEIGHT": 3}
PACKS = ROOT / "data" / "training"
REG4 = ROOT / "reports" / "registry" / "calib_season_r4_20261228.jsonl"


def overlay():
    assert DQ.ON and DQ.DERIVED["qb_proj.SEASON_WEIGHT"] == (1.0, 3.0, 9.0)
    maps = {w: json.loads(W.own_path(w, FIX).read_text()) for w in W.WINDOWS}
    p = DQ.overlay_path(ROOT / ".cache")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(maps))
    print(p, {w: len(m) for w, m in maps.items()})


def _load(p):
    return json.loads(gzip.decompress(p.read_bytes()))


def packs():
    import own_model_eval as E
    ids = E.sleeper_to_gsis()
    on = json.loads(W.own_path("six", FIX).read_text())
    today = json.loads(W.own_path("six", {}).read_text())
    diff = Counter()
    out = {"seasons": {}}
    for y in range(2020, 2026):
        p = PACKS / f"rows_{y}.json.gz"
        old = _load(p)
        new = []
        st = Counter()
        for r in old:
            r2 = dict(r)
            if r.get("pos") == "QB":
                k = DQ.row_key(r, r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
                if k in on and on[k] is not None:
                    r2["qb_own"] = round(float(on[k]), 3)
                    st["set"] += 1
                    t = today.get(k)
                    st["pre_equals_today_map"] += int(t is not None and round(float(t), 3) == r.get("qb_own"))
                else:
                    st["no_key"] += 1
            new.append(r2)
            for f in set(r) | set(r2):
                if r.get(f) != r2.get(f):
                    diff[f"{r.get('pos')}.{f}"] += 1
        p.write_bytes(gzip.compress(json.dumps(new, separators=(",", ":")).encode(), 9))
        out["seasons"][y] = {"rows": len(old), **st}
    out["column_diff"] = dict(diff)
    (W.OUT / "res_r4_repack.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out))


def parity():
    """ON: the served Base QB walk on the rows own_model_eval now reads (packs + overlay) equals the harness's
    joint_fixed arm (rows re-made under the 2027 values); forced off: the stored rows give today's served walk.
    The wirecheck (scripts/dev/qbstat/wirecheck.py six|wide) is run beside this, in its own process."""
    import numpy as np
    assert DQ.ON
    F_on = W.Frame()                       # packs (switched on) + overlay
    on = F_on.served()
    DQ.ON = False
    try:
        F_off = W.Frame()
        ref = F_off.served(F_off.arm_rows(W.load_own(FIX)))
    finally:
        DQ.ON = True
    k_on = [W.key(r) for r in F_on.rows]
    k_off = [W.key(r) for r in F_off.rows]
    same_order = k_on == k_off
    own_on = np.array([float(r.get("qb_own") or np.nan) for r in F_on.rows])
    own_ref = np.array([float(r.get("qb_own") or np.nan) for r in F_off.arm_rows(W.load_own(FIX))])
    res = {"same_rows": same_order, "rows": len(k_on),
           "qb_own_max_abs_diff_vs_harness": float(np.nanmax(np.abs(own_on - own_ref))),
           "served_max_abs_diff_vs_harness_fixed": float(np.nanmax(np.abs(on - ref)))}
    (W.OUT / "res_r4_parity.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


if __name__ == "__main__":
    {"overlay": overlay, "packs": packs, "parity": parity}[sys.argv[1]]()
