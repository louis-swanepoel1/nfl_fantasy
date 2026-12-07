"""Review: blend_live.column_guard and input_guard replayed on 2022-26 history for RB's new derived columns
(each week against the profile of its 8 weeks before, as train_blend builds it)."""
import sys; sys.path[:0] = ['scripts', 'scripts/dev/bakeoff']
import numpy as np, train_blend as TB, blend_live as BL
I = TB.Inputs('RB', root='.cache/blend/rb/mat3', wf_dir='.cache/blend/rb/wf3'); M = I.M
cols = ['rqdc_x', 'rqdt_x', 'rqbdc_x', 'rqbdt_x', 'rqswt_x', 'rw15i_x']
X = {c: TB.col_values(I, c) for c in cols}
weeks = sorted({(int(a), int(b)) for a, b in zip(M.season, M.week) if a >= 2022})
class Mod: pass
trips = {c: [] for c in cols}; worst = {c: {} for c in cols}; n = 0
for s, w in weeks:
    if w < BL.GUARD_FROM_WEEK: continue
    keep = TB.guard_weeks(M, s, w)
    prof = TB.column_profile(I, keep, cols)
    m = (M.season == s) & (M.week == w)
    rows = [{c: (None if np.isnan(X[c][i]) else float(X[c][i])) for c in cols} for i in np.where(m)[0]]
    if len(rows) < BL.GUARD_MIN_ROWS: continue
    n += 1
    for c in cols:
        if c not in prof: continue
        mod = Mod(); mod.pos = 'RB'; mod.exp = {"guards": {"columns": {"cols": {c: prof[c]}}}}
        ok, det = BL.column_guard(mod, rows, w)
        if not ok: trips[c].append((s, w, det["tripped"]))
print('weeks replayed', n)
for c in cols:
    print(c, 'column-guard trips:', len(trips[c]), trips[c][:4])
