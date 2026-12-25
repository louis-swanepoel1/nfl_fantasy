#!/usr/bin/env python3
"""RB first game: one extra diagnostic, registered here before it is scored (it was not in reg.py):
rb_first_game_shift / split_matrix_flag = the primary's own result (same d_Y, same rows) split by whether the
matrix's live-knowable column a_mate_out_new_csh >= 0.40 also flags the row. Cannot adopt. Research only.

    split.py JOIN CUTS_DIR        # registers (once), scores, records, adds key split_matrix_flag to the json
"""
from __future__ import annotations

import importlib.util
import json
import os
import statistics
import sys
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("rbfirst_score", HERE / "score.py")
S = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = S
spec.loader.exec_module(S)
M, REG, SH, LN, P = S.M, S.REG, S.SH, S.LN, S.P
VARIANT = "split_matrix_flag"
SPEC = ("Diagnostic, added after the primary was scored: the primary's result (same d_Y) on the T rows the matrix's "
        "a_mate_out_new_csh >= 0.40 also flags against the T rows it does not; MAE gain and bias on each part. "
        "Cannot adopt.")


def main(join_path, cuts):
    reg = P.Registry(REG.PATH)
    if reg.entry(REG.SHIFT, VARIANT) is None:
        reg.register(REG.SHIFT, VARIANT, SPEC, primary=False)          # before the score below
    rows = M.load(join_path)["rows"]
    T, B = M.targets(rows)
    frame = S.load_frame(cuts, "RB")
    keys, mask = S.tmask(frame, T)
    d = SH.by_season(T, B, M.SEASONS)
    y = [r["y"] for r in frame]
    a = [r["served"] for r in frame]
    b = SH.after(frame, keys, lambda r: d[r["season"]])
    clus = [f"{r['season']}|{r['week']}|{r['team']}" for r in frame]
    flag = {SH.key_of(r): (r.get("out_new") is not None and r["out_new"] >= M.EVENT_NEW - 1e-9) for r in T}
    out = {}
    for name, want in (("matrix_flags", True), ("matrix_does_not", False)):
        m = [mk and flag[SH.key_of(r)] == want for r, mk in zip(frame, mask)]
        ps = LN.pooled_subset(y, a, b, clus, m)
        ix = [i for i in range(len(y)) if m[i]]
        out[name] = {"n": ps["n"], "gain": round(ps["gain"], 4), "se": round(ps["se"], 4), "z": round(ps["z"], 3),
                     "bias_before": round(statistics.fmean(y[i] - a[i] for i in ix), 4),
                     "median_before": round(statistics.median(y[i] - a[i] for i in ix), 4),
                     "mae_before": round(statistics.fmean(abs(y[i] - a[i]) for i in ix), 4),
                     "mae_after": round(statistics.fmean(abs(y[i] - b[i]) for i in ix), 4),
                     "by_season_n": {str(s): sum(frame[i]["season"] == s for i in ix) for s in M.SEASONS}}
    f, g = out["matrix_flags"], out["matrix_does_not"]
    reg.record(REG.SHIFT, VARIANT, {
        "summary": f"matrix flags {f['n']} T rows: bias before {f['bias_before']:+.2f}, primary's gain "
                   f"{f['gain']:+.4f} (z {f['z']:+.2f}); the other {g['n']}: bias before {g['bias_before']:+.2f}, "
                   f"gain {g['gain']:+.4f} (z {g['z']:+.2f})", **out})
    J = json.loads(S.OUT_JSON.read_text())
    J[VARIANT] = out
    S.OUT_JSON.write_text(json.dumps(J, indent=1, default=str) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:3])
