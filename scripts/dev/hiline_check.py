"""Full check of the high-line lift as wired (blend_model.HI_LINE_POS, train_blend.hi_line_g; reports/hi_line_build.md).

The served path is the starters-over research frame (scripts/research_starters_over.py `frame`: the walk-forward
series of blend-train, each week's walk-forward median shift, WR's level table, the line / QB-change / return lean),
which reproduces the measure's served number to 1e-9. On it:
  - g per week comes from the training job's own function (train_blend.hi_line_g on the blend matrix, fitted on
    graded rows before that week only), not the research's re-implementation;
  - the lift is applied through blend_model.hi_line_lift on an export carrying that g;
  - every view: pooled, by season, 2026, implied-25+ rows, starters at 25+, own_views event subsets, and the share
    of rows above the number.

    SO_OUT=/tmp/o8/out SO_CACHE=<main .cache> python3 scripts/dev/hiline_check.py [--matrix .cache/blend/mat]
"""
from __future__ import annotations

import argparse
import gzip
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import blend_model as BM  # noqa: E402
import own_views as OV  # noqa: E402
import protocol as P  # noqa: E402
import research_starters_over as RS  # noqa: E402
import train_blend as TB  # noqa: E402


def weekly_g(pos, orders, root):
    I = TB.Inputs(pos, root=root)
    return {int(o): TB.hi_line_g(I, int(o) // 100, int(o) % 100) for o in orders}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--matrix", default=str(TB.WORK / "mat"))
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    A = RS.load()
    rows = json.load(gzip.open(RS.CACHE / "own_model_rows.json.gz"))["rows"]
    assert len(rows) == len(A["pos"])
    order = A["season"] * 100 + A["week"]
    tmp = Path(tempfile.mkdtemp()) / "registry.json"
    shutil.copy(RS.REG, tmp)          # the research registry's pre-registration; the check never rewrites it
    reg = P.Registry(tmp)
    out, gs = {}, {}
    lines = ["| Position | Pooled | W/T | 2021 .. 2026 % | 2026 | Targeted (top at 25+) | Targeted 2026 | Above the number | Verdict |",
             "|---|---|---|---|---|---|---|---|---|"]
    for pos in ("RB", "TE"):
        m = A["k"] & (A["pos"] == pos)
        G = weekly_g(pos, np.unique(order[m]), a.matrix)
        gs[pos] = {o: v["g"] for o, v in G.items()}
        b = A["served"].copy()
        for i in np.where(m)[0]:
            exp = {"hi_line": G[int(order[i])]}
            imp = None if np.isnan(A["implied"][i]) else float(A["implied"][i])
            b[i] = max(A["served"][i] * (1.0 + BM.hi_line_lift(exp, pos, imp)), 0.0)
        ev = A["implied"] >= BM.HI_LINE_IMPLIED
        res = RS.judge(A, reg, f"{pos} starters over", f"{pos.lower()}_hi_line", A["served"], b, pos, lines.append,
                       only=ev)
        # extra views: every implied-25+ row, 2026 at 25+, the event subsets, the moved rows
        cl = A["cluster"].tolist()
        recs = [dict(r, actual=float(y), season=int(s), week=int(w)) for r, y, s, w in
                zip(rows, A["actual"], A["season"], A["week"])]
        idx = np.where(m)[0]
        sub = [recs[i] for i in idx]
        sa, sb, sc = A["served"][idx].tolist(), b[idx].tolist(), [cl[i] for i in idx]
        views = {"implied 25+": OV.subset_compare(sub, sa, sb, lambda r: (r.get("implied") or 0) >= 25, sc),
                 "implied 25+ 2026": OV.subset_compare(sub, sa, sb, lambda r: (r.get("implied") or 0) >= 25
                                                       and r["season"] == 2026, sc)}
        for e in OV.EVENTS:
            views[e] = OV.subset_compare(sub, sa, sb, lambda r, e=e: OV.events(r)[e], sc)
        moved = m & (np.abs(b - A["served"]) > 1e-12)
        res["views"] = views
        res["moved_rows"] = int(moved.sum())
        res["mean_move"] = float(np.mean((b - A["served"])[moved])) if moved.any() else 0.0
        res["g_last_by_season"] = {s: max((o, g) for o, g in gs[pos].items() if o // 100 == s)[1] for s in RS.T}
        out[pos] = res
    print("\n".join(lines))
    for pos, r in out.items():
        print(f"\n{pos}: moved rows {r['moved_rows']}, mean move {r['mean_move']:+.3f}; g (last week of each season) "
              + " ".join(f"{s}: {g:+.3f}" for s, g in r["g_last_by_season"].items()))
        print("| View | n | gain % | z |\n|---|---|---|---|")
        for k, v in r["views"].items():
            print(f"| {k} | {v.get('n')} | {100 * (v.get('pct') or 0):+.2f}% | {v.get('z')} |")
    if a.out:
        Path(a.out).write_text(json.dumps(dict(results=out, g=gs), indent=1, default=float))


if __name__ == "__main__":
    main()
