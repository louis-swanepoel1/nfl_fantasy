"""Review: blend_live.column_guard replayed on 2022-26 history for every derived input (blend_model.DERIVED_X) of
RB, WR and TE, each forced influential: each week against the profile of its 8 weeks before, as train_blend builds
it (the column profile and the input profile of the derived input's two fields). Also counts the weeks a broken
copy trips: x10 (values far outside on event rows) and all missing.
Usage: .cache/venv/bin/python scripts/dev/blendrb/review/colguard_replay.py [RB WR TE] [--root DIR]"""
import sys; sys.path[:0] = ['scripts', 'scripts/dev/bakeoff']
import numpy as np, train_blend as TB, blend_live as BL, blend_model as BM

args = sys.argv[1:]
root = '.cache/blend/rb/mat3'
if '--root' in args:
    i = args.index('--root'); root = args[i + 1]; del args[i:i + 2]
poss = args or ['RB', 'WR', 'TE']


class Mod:
    pass


def nz(v):
    return None if np.isnan(v) else float(v)


for pos in poss:
    I = TB.Inputs(pos, root=root, wf_dir='.cache/blend/rb/wf3'); M = I.M
    der = BM.DERIVED_X[pos]
    cols = sorted(der)
    fields = sorted({f for spec in der.values() for f in spec[:2]})
    X = {c: TB.col_values(I, c) for c in cols + fields}
    weeks = sorted({(int(a), int(b)) for a, b in zip(M.season, M.week) if a >= 2022})
    res = {c: {"ok": [], "x10": 0, "nan": 0, "judged": 0} for c in cols}
    n = 0
    for s, w in weeks:
        if w < BL.GUARD_FROM_WEEK:
            continue
        keep = TB.guard_weeks(M, s, w)
        prof = TB.column_profile(I, keep, cols)
        inp = TB.input_profile(I, s, w, fields)["cols"]
        idx = np.where((M.season == s) & (M.week == w))[0]
        if len(idx) < BL.GUARD_MIN_ROWS:
            continue
        n += 1
        base = [{c: nz(X[c][i]) for c in cols + fields} for i in idx]
        for c in cols:
            if c not in prof:
                continue
            mod = Mod(); mod.pos = pos
            mod.exp = {"guards": {"inputs": {"cols": inp}, "columns": {"cols": {c: prof[c]}}}}
            ok, det = BL.column_guard(mod, base, w)
            if not ok:
                res[c]["ok"].append((s, w, det["tripped"]))
            if det.get("checked"):
                res[c]["judged"] += 1
            big = [dict(r, **{c: (None if r[c] is None else r[c] * 10)}) for r in base]
            res[c]["x10"] += not BL.column_guard(mod, big, w)[0]
            gone = [dict(r, **{c: None}) for r in base]
            res[c]["nan"] += not BL.column_guard(mod, gone, w)[0]
    print(f'{pos}: weeks replayed {n}')
    print('| Column | Trips (clean) | Weeks judged on event rows | x10 trips | all-missing trips |')
    print('|---|---|---|---|---|')
    for c in cols:
        r = res[c]
        print(f'| {pos} `{c}` | {len(r["ok"])} | {r["judged"]} | {r["x10"]} | {r["nan"]} |')
        for t in r["ok"][:3]:
            print('   ', t)
