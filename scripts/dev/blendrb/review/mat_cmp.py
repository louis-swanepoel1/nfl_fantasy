import sys; sys.path[:0]=['scripts','scripts/dev/bakeoff']
import numpy as np, data as D, blend_model as BM
a = D.Mat('RB', '.cache/blend/mat'); b = D.Mat('RB', '.cache/blend/rb/mat3')
print('n', a.n, b.n, 'cols', len(a.cols), len(b.cols))
extra = [c for c in b.cols if c not in a.cols]; print('new cols', extra, 'dropped', [c for c in a.cols if c not in b.cols])
print('order prefix same', b.cols[:len(a.cols)] == a.cols)
for f in ('season','week','pid','y','graded'):
    print(f, np.array_equal(getattr(a,f), getattr(b,f)))
Xa = a.X; Xb = b.X[:, [b.cols.index(c) for c in a.cols]]
print('shared X equal (nan-aware)', np.array_equal(Xa, Xb, equal_nan=True))
# derived recompute
Xd, cd = D.add_derived(a.X, a.cols, 'RB')
for n in extra:
    print(n, np.array_equal(Xd[:, cd.index(n)], b.X[:, b.cols.index(n)], equal_nan=True),
          'nonzero', int(np.nansum(b.X[:, b.cols.index(n)] != 0)), 'nan', int(np.isnan(b.X[:, b.cols.index(n)]).sum()))
