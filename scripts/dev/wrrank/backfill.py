"""Adds the rank member's series (R3m, R3) to a keyed walk-forward file written before its position had a rank
member (WR, reports/wr_rank_member_build.md). Offline; numpy only (no member is refitted but R3m itself).

    LEDGER_DIR=<ledger copy> python3 scripts/dev/wrrank/backfill.py WR [--root MAT_DIR] [--wf-dir WF_DIR]

Week by week, in order, for every week the file already holds: exactly what `train_blend.py extend` writes for the
two series, with the training job's own functions and the file's own L2 and M1 numbers (which extend itself wrote):
  R3m  train_blend.fit_r3m as of the week (rows before it with a weekly scrape), scored by blend_model.score_rank on
       train_blend.hist_rows (a row whose scrape fails own_model.rank_fresh carries no rank, so it has no R3m);
  R3   train_blend.recipes' ranked spec (the learned weight, train_blend.rank_weight, as of the week) on the row's
       L2, M1 and R3m; a row without a fresh rank takes the unranked spec: its E4 number.
No other series, tag or parameter in the file changes. Restartable: a week whose rows all have R3 is skipped; the file
is rewritten atomically after each week. After it, `train_blend.py fit/extend/current` run as usual.
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402

SCRIPTS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(SCRIPTS), str(SCRIPTS / "dev" / "bakeoff"), str(SCRIPTS / "dev" / "bakeoff" / "ranks")]

NAMES = ("R3m", "R3")


def BM_rank_extra(pos):
    import blend_model as BM
    return BM.rank_extra(pos)


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def week_series(I, s, w):
    """({"R3m": {key: v}, "R3": {key: v}}, the week's rank weight) for week (s, w)'s graded rows, from rows and
    walk-forward numbers before it."""
    import blend_model as BM
    import train_blend as TB
    M = I.M
    idx = np.where(M.test(s, w))[0]
    member = TB.fit_r3m(I, s, w)
    rec = TB.recipes(I, s, w)["this_week"]
    l2, m1 = I.wf("L2"), I.wf("M1")
    out = {n: {} for n in NAMES}
    for i, row in zip(idx, TB.hist_rows(I, idx)):
        if np.isnan(l2[i]) or np.isnan(m1[i]):
            continue
        key = TB.wf_key(s, w, row["pid"])
        mem = {"L2": float(l2[i]), "M1": float(m1[i]), "R3m": BM.score_rank(member, row)}
        if mem["R3m"] is not None:
            out["R3m"][key] = float(mem["R3m"])
        v = BM.apply_spec(rec["unranked" if mem["R3m"] is None else "ranked"], mem, row)
        if v is not None:
            out["R3"][key] = float(v)
    return out, rec["ranked"]["rank_weight"]


def backfill(pos, root=None, wf_dir=None, replace=False):
    import train_blend as TB
    if pos not in TB.RANK_WEIGHT:
        raise SystemExit(f"{pos}: not a position whose rank member is added this way ({sorted(TB.RANK_WEIGHT)})")
    I = TB.Inputs(pos, root, wf_dir)
    st = I.store()
    if st is None:
        raise SystemExit(f"no keyed walk-forward file at {I.wf_file()}")
    weeks = sorted((tuple(int(x) for x in k.split("|")) for k in st["weeks"]))
    done = []
    for s, w in weeks:
        if s not in TB.TARGETS:
            continue
        M = I.M
        idx = np.where(M.test(s, w))[0]
        st = I.store()
        have = st["series"].get("R3", {})
        if not replace and len(idx) and all(TB.wf_key(s, w, M.pid[i]) in have for i in idx if not np.isnan(I.wf("E4")[i])):
            continue
        ser, wt = week_series(I, s, w)
        st = I.store()
        rx = list(BM_rank_extra(pos))
        for n in NAMES:
            if replace:              # the week's old numbers go first (a row may lose its number, never keep a stale one)
                for i in idx:
                    st["series"].get(n, {}).pop(TB.wf_key(s, w, M.pid[i]), None)
            st["series"].setdefault(n, {}).update(ser[n])
        tag = st["weeks"][f"{s}|{w}"]
        if replace:                  # the rank member's input design, on the week and (once every week is done) the file
            for t in (tag.setdefault("inputs", {}), ) + ((st.setdefault("inputs", {}),) if (s, w) == weeks[-1] else ()):
                t.pop("rank_extra", None)
                if rx:
                    t["rank_extra"] = rx
        if "series" in tag:
            tag["series"] = sorted(set(tag["series"]) | {n for n in NAMES if ser[n]})
        tag["rank_weight"] = wt
        TB._write_store(I, st)
        done.append((s, w))
        if w == 2 or (s, w) == weeks[-1]:
            log(pos, s, w, "rank weight", wt["w"], "rows", len(ser["R3"]), "with a fresh rank", len(ser["R3m"]))
    log(pos, "weeks added", len(done), "of", len(weeks), I.wf_file())
    return done


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("pos")
    ap.add_argument("--root")
    ap.add_argument("--wf-dir")
    ap.add_argument("--replace", action="store_true",
                    help="refit both series for every week (after blend_model.RANK_RET_POS changes the rank member's "
                         "inputs) and tag the weeks and the file with the member's extra inputs; in week order")
    x = ap.parse_args()
    backfill(x.pos, x.root, x.wf_dir, x.replace)
