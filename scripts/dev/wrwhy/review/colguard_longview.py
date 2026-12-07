"""Review (gap-wr): blend_live.column_guard replayed on 2022-26 WR history for the long-view columns K3 frees
(blend_model.WR_LONG_VIEW), each forced into the guard, plus the three columns main's WR export guarded and the
refit dropped (p_age, p_den_snap_offense_snaps_l1_n, vol) as a reference. Each week is judged against the profile of
its guard weeks before (train_blend.guard_weeks / column_profile), as the export's guard is built. Also counts the
weeks a broken copy trips (x10, all missing).
Usage: .cache/venv/bin/python scripts/dev/wrwhy/review/colguard_longview.py [--root DIR]"""
import sys
sys.path[:0] = ['scripts', 'scripts/dev/bakeoff']
import numpy as np  # noqa: E402
import blend_live as BL  # noqa: E402
import blend_model as BM  # noqa: E402
import train_blend as TB  # noqa: E402

args = sys.argv[1:]
root = '.cache/blend/fix2/mat2_WR'
if '--root' in args:
    root = args[args.index('--root') + 1]
I = TB.Inputs('WR', root=root, wf_dir='.cache/blend/wrwhy/wf_k3')
M = I.M
cols = list(BM.WR_LONG_VIEW) + ['p_age', 'p_den_snap_offense_snaps_l1_n', 'vol']
cols = [c for c in cols if c in M.ci or c == 'vol']
X = {}
for c in cols:
    try:
        X[c] = TB.col_values(I, c)
    except Exception as e:  # noqa: BLE001
        print('skip', c, type(e).__name__, e)
cols = [c for c in cols if c in X]


class Mod:
    pos = 'WR'


def nz(v):
    return None if np.isnan(v) else float(v)


res = {c: {"trips": [], "judged": 0, "x10": 0, "nan": 0} for c in cols}
n = 0
for s, w in sorted({(int(a), int(b)) for a, b in zip(M.season, M.week) if a >= 2022}):
    if w < BL.GUARD_FROM_WEEK:
        continue
    idx = np.where((M.season == s) & (M.week == w))[0]
    if len(idx) < BL.GUARD_MIN_ROWS:
        continue
    prof = TB.column_profile(I, TB.guard_weeks(M, s, w), cols)
    n += 1
    base = [{c: nz(X[c][i]) for c in cols} for i in idx]
    for c in cols:
        if c not in prof:
            continue
        m = Mod()
        m.exp = {"guards": {"columns": {"cols": {c: prof[c]}}}}
        ok, det = BL.column_guard(m, base, w)
        res[c]["judged"] += bool(det.get("checked"))
        if not ok:
            res[c]["trips"].append((s, w, det.get("tripped")))
        res[c]["x10"] += not BL.column_guard(m, [dict(r, **{c: None if r[c] is None else r[c] * 10}) for r in base], w)[0]
        res[c]["nan"] += not BL.column_guard(m, [dict(r, **{c: None}) for r in base], w)[0]
print(f'WR: weeks replayed {n}')
print('| Column | Clean trips | Weeks judged | x10 trips | all-missing trips |\n|---|---|---|---|---|')
for c in cols:
    r = res[c]
    print(f'| `{c}` | {len(r["trips"])} | {r["judged"]} | {r["x10"]} | {r["nan"]} |')
    for t in r["trips"][:4]:
        print('   ', t)
