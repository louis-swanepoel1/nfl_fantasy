"""blendrb round: RB's keyed walk-forward file rebuilt on a matrix with RB's derived inputs (offline; numpy).
reports/blendrb_round.md, "The rebuilt history".

    .cache/venv/bin/python scripts/dev/blendrb/rebuild_rb.py MAT_DIR NEW_WF_DIR OLD_WF_FILE [UNTIL_S UNTIL_W]
    .cache/venv/bin/python scripts/dev/blendrb/rebuild_rb.py --control MAT_DIR OLD_WF_FILE S W [S W ...]

Why not blendfix/rebuild_wf.py (train_blend.extend from scratch, as WR and TE were rebuilt): RB's history is the
bake-off's units, and its 2021-24 families hold members train_blend has no exporter for (A3, H3 in 2021-22; L5 in
2022-24), so `extend` refuses those weeks. Instead, week by week in order, exactly the members that read every
matrix column, so the derived inputs too, are refitted with train_blend's own fitters as of that week (L2 weekly; L3
and H1 at the 4-week block's first week; A4 weekly on the rebuilt L2 history) and scored by blend_model (the
derived inputs computed from each row's two fields, as live). Every other member is read from the old file: M1 drops
the extra inputs (train_blend.m1_columns), H5 reads only the columns all three matrices share (h5_columns: RB's
derived names are not among them), the champion and R3m read no matrix column; their numbers are unchanged by
construction. A3, H3 and L5 (no exporter) are kept as the bake-off stored them; they are no 2025-26 family member and
reach the current stack only through the old seasons' E3/R3 numbers (the shift constants). Each week's recipes are
then refitted (train_blend.recipes on the rebuilt history: stack weights on the last 6,000 rows, the shifts) and every
recipe series of the week recomputed (E3, R3, E6), as `extend` does. Every week is tagged with RB's inputs and
records what was refitted and what was kept.

--control: the same refit on the old matrix (no derived inputs) for the given weeks, compared with the old file's
numbers (must reproduce them).
"""
from __future__ import annotations

import gzip
import json
import os
import sys
import time
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "scripts", ROOT / "scripts" / "dev" / "bakeoff"):
    sys.path.insert(0, str(p))

import numpy as np  # noqa: E402

import blend_model as BM  # noqa: E402
import train_blend as TB  # noqa: E402

POS = "RB"
# The members that read the matrix's columns; A4 is L2 + credibility. M1 and H5 read the champion's om_* (legacy)
# columns too: refitted when the champion's fields change (league points history, reports/league_points_build.md).
REFIT = ("L2", "L3", "H1", "A4", "M1", "H5")
TAG = "blendrb rebuild"


def _fitted(I, s, w, cache):
    out = {}
    for n in [x for x in REFIT if x != "A4"]:
        key = (n, s, TB.fw_of(w) if n in TB.BLOCK_MEMBERS else w)
        if key not in cache:
            cache[key] = TB.FITTERS[n](I, s, w)
        out[n] = cache[key]
    out["A4"] = TB.fit_a4(I, s, w)        # on L2's walk-forward history (rebuilt for earlier weeks)
    return out


def week_numbers(I, s, w, cache):
    """{series: {key: value}} for week (s, w): the refitted members, the kept members, the week's recipe series."""
    M = I.M
    idx = np.where(M.test(s, w))[0]
    mem_exp = _fitted(I, s, w, cache)
    B = BM.Blend({"pos": POS, "members": mem_exp, "recipes": {}})
    rows = TB.hist_rows(I, idx)
    rec = TB.recipes(I, s, w)
    specs = {}
    for r in (rec["this_week"], rec["later"]):
        for spec in (r.values() if "kind" not in r else [r]):
            specs[spec["series"]] = spec
    fam = TB.picks(POS, s)
    names = sorted({n for sp in specs.values() for n in sp["members"]} | {"M1", "H5", "R3m", "champ"})
    kept = [n for n in names if n not in REFIT]
    stored = {n: I.wf(n) for n in kept}
    out = {}
    for i, row in zip(idx, rows):
        key = TB.wf_key(s, w, row["pid"])
        mem, _ = B.member_numbers(row)
        for n in REFIT:
            if mem.get(n) is not None:
                out.setdefault(n, {})[key] = float(mem[n])
        for n in kept:
            v = stored[n][i]
            mem[n] = None if np.isnan(v) else float(v)
        if mem.get("R3m") is None:          # the ranks test's fill, as extend
            mem["R3m"] = sum(mem[n] for n in ["champ"] + fam) / (1 + len(fam))
        for name, spec in specs.items():
            v = BM.apply_spec(spec, mem, row)
            if v is not None:
                out.setdefault(name, {})[key] = float(v)
    return out, idx, kept


def main(mat, new_wf, old_file, until=None):
    new_wf = Path(new_wf)
    f = new_wf / f"{POS}.json.gz"
    if not f.exists():
        st = json.loads(gzip.decompress(Path(old_file).read_bytes()))
        st["inputs"] = BM.input_tag(POS)
        new_wf.mkdir(parents=True, exist_ok=True)
        f.write_bytes(TB._dump_store(st))
    I = TB.Inputs(POS, root=mat, wf_dir=new_wf)
    M = I.M
    weeks = sorted({(int(a), int(b)) for a, b, g in zip(M.season, M.week, M.graded) if g and a in TB.TARGETS})
    if until:
        weeks = [x for x in weeks if x <= tuple(until)]
    cache, t0 = {}, time.time()
    for s, w in weeks:
        st = I.store()
        tag = f"{s}|{w}"
        wk = st["weeks"].get(tag) or {}
        if wk.get("source", "").startswith(TAG) and wk.get("inputs") == BM.input_tag(POS):
            continue            # rebuilt by this tool on today's inputs (a week of an older design is refitted)
        t = time.time()
        out, idx, kept = week_numbers(I, s, w, cache)
        for name, vals in out.items():
            st["series"].setdefault(name, {}).update(vals)
        fam = TB.picks(POS, s)
        st["weeks"][tag] = {"source": f"{TAG} (reports/blendrb_round.md)", "rows": int(len(idx)),
                            "series": sorted(out), "refit": list(REFIT), "kept": kept,
                            "no_exporter": [n for n in fam if n not in TB.FITTERS],
                            "inputs": BM.input_tag(POS)}
        TB._write_store(I, st)
        for k in [k for k in cache if (k[1], k[2]) < (s, TB.fw_of(w))]:
            cache.pop(k)
        TB.log(POS, s, w, f"{time.time() - t:.1f}s", f"total {time.time() - t0:.0f}s")


def control(mat, old_file, weeks):
    """Refit on the old matrix for the given weeks; the largest difference from the old file, per series."""
    import shutil
    import tempfile
    d = Path(tempfile.mkdtemp())
    shutil.copy(old_file, d / f"{POS}.json.gz")
    I = TB.Inputs(POS, root=mat, wf_dir=d)
    st = I.store()
    cache = {}
    for s, w in weeks:
        out, idx, kept = week_numbers(I, s, w, cache)
        print(s, w, len(idx), "rows; kept", kept, "max |refit - stored|:", control_diffs(out, st["series"]),
              flush=True)
    shutil.rmtree(d)


def control_diffs(out, series):
    """{series: largest |refit - stored| over this week's keys the old file holds, or "absent in old (n rows)" when
    it holds none of them (a series the old file never wrote for the week: 2026 W12 has no H1; review N1)}."""
    res = {}
    for n, vals in sorted(out.items()):
        old = series.get(n) or {}
        d = [abs(v - old[k]) for k, v in vals.items() if k in old]
        res[n] = float(f"{max(d):.3g}") if d else f"absent in old ({len(vals)} rows)"
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--control":
        control(a[1], a[2], [(int(a[i]), int(a[i + 1])) for i in range(3, len(a), 2)])
    else:
        main(a[0], a[1], a[2], (int(a[3]), int(a[4])) if len(a) > 4 else None)
