"""Review: rebuild_rb control on weeks where a refitted series is absent in the old file (2026 W12 has no H1)."""
import sys, shutil, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import rebuild_rb as RR
import numpy as np
mat, old, weeks = sys.argv[1], sys.argv[2], [(int(sys.argv[i]), int(sys.argv[i+1])) for i in range(3, len(sys.argv), 2)]
d = Path(tempfile.mkdtemp()); shutil.copy(old, d / "RB.json.gz")
I = RR.TB.Inputs("RB", root=mat, wf_dir=d); st = I.store(); cache = {}
for s, w in weeks:
    out, idx, kept = RR.week_numbers(I, s, w, cache)
    res = {}
    for n, vals in out.items():
        ks = [k for k in vals if k in st["series"].get(n, {})]
        res[n] = f"{max(abs(vals[k]-st['series'][n][k]) for k in ks):.2g} ({len(ks)}/{len(vals)})" if ks else f"absent in old ({len(vals)})"
    print(s, w, len(idx), res, flush=True)
shutil.rmtree(d)
