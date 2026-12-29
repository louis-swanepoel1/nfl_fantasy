"""Stage 11 (reports/stage11_base_priors.md): the Base model's prior and shape constants, measured.

    python scripts/dev/stage11/run.py base                 # control walk, every position (once)
    python scripts/dev/stage11/run.py vars NAME [NAME...]  # variants (own_model settings changed, fields re-made,
                                                           # walked rolling-origin), 4 at a time
    python scripts/dev/stage11/run.py table                # sensitivity table + nested pick per family

Offline, numpy. Reads .cache, writes only under STAGE11_OUT (a scratch folder) and reports/registry/.
A variant is own_model with one module constant changed (own_model_exp.refields' method): every om_* field is
re-made from history under the setting, the model refitted each week on earlier weeks, and scored against the
control on identical rows (paired, clustered by team-game). Not read by any build.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))

import calibrate as C  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import protocol as P  # noqa: E402

OUT = Path(os.environ.get("STAGE11_OUT", "/tmp/stage11"))
POS = ("RB", "WR", "TE", "K")       # QB and DEF read none of these constants (asserted by the `fields` check)
REG = E.ROOT / "reports" / "registry" / "stage11_base_priors.jsonl"


def scale(d, f):
    return {k: v * f for k, v in d.items()}


# name -> (family, {own_model attribute: value}).  "sens" = the +-50% one-at-a-time pass; "grid" = the tuned families.
VARIANTS = {
    "control": ("control", {}),
    "SHRINK_K=1.5": ("SHRINK_K", {"SHRINK_K": 1.5}), "SHRINK_K=4.5": ("SHRINK_K", {"SHRINK_K": 4.5}),
    "PREV_W=0.25": ("PREV_W", {"PREV_W": 0.25}), "PREV_W=0.75": ("PREV_W", {"PREV_W": 0.75}),
    "PRIOR_PPG x0.5": ("PRIOR_PPG", {"PRIOR_PPG": scale(OM.PRIOR_PPG, 0.5)}),
    "PRIOR_PPG x1.5": ("PRIOR_PPG", {"PRIOR_PPG": scale(OM.PRIOR_PPG, 1.5)}),
    "PPC/PPT x0.5": ("PPC_PPT", {"PPC_PRIOR": scale(OM.PPC_PRIOR, 0.5), "PPT_PRIOR": scale(OM.PPT_PRIOR, 0.5)}),
    "PPC/PPT x1.5": ("PPC_PPT", {"PPC_PRIOR": scale(OM.PPC_PRIOR, 1.5), "PPT_PRIOR": scale(OM.PPT_PRIOR, 1.5)}),
    "LEVEL_K=0.5": ("LEVEL_K", {"LEVEL_K": 0.5}), "LEVEL_K=1.5": ("LEVEL_K", {"LEVEL_K": 1.5}),
    "COND_K=1.5": ("COND_K", {"COND_K": 1.5}), "COND_K=4.5": ("COND_K", {"COND_K": 4.5}),
    "COND_CORE x0.5": ("COND_CORE", {"COND_CORE_TGT": 0.05, "COND_CORE_CAR": 0.15}),
    "COND_CORE x1.5": ("COND_CORE", {"COND_CORE_TGT": 0.15, "COND_CORE_CAR": 0.45}),
    "PART_N=2": ("PART_N", {"PART_N": 2}), "PART_N=6": ("PART_N", {"PART_N": 6}),
}
GRIDS = {   # registered before any grid value was scored; today's value is each family's control
    "SHRINK_K": [0.5, 1.0, 1.5, 2.0, 3.0, 4.5, 6.0, 9.0],
    "PREV_W": [0.0, 0.25, 0.375, 0.5, 0.625, 0.75, 1.0],
    "COND_K": [0.75, 1.5, 2.0, 3.0, 4.5, 6.0, 9.0],
    "PART_N": [2, 3, 4, 5, 6, 8],
    "PRIOR_PPG": [0.5, 0.75, 1.0, 1.25, 1.5],
    "PPC_PPT": [0.5, 0.75, 1.0, 1.25, 1.5],
}
TODAY = {"SHRINK_K": 3.0, "PREV_W": 0.5, "COND_K": 3.0, "PART_N": 4, "PRIOR_PPG": 1.0, "PPC_PPT": 1.0}
for fam, grid in GRIDS.items():
    for v in grid:
        if v == TODAY[fam]:
            continue
        if fam == "PRIOR_PPG":
            name, st = f"PRIOR_PPG x{v:g}", {"PRIOR_PPG": scale(OM.PRIOR_PPG, v)}
        elif fam == "PPC_PPT":
            name, st = f"PPC/PPT x{v:g}", {"PPC_PRIOR": scale(OM.PPC_PRIOR, v), "PPT_PRIOR": scale(OM.PPT_PRIOR, v)}
        else:
            name, st = f"{fam}={v:g}", {fam: v}
        VARIANTS.setdefault(name, (fam, st))


def rows_private(log=print):
    """own_model_eval.augmented_rows, but a rebuilt file goes to OUT, never to the shared cache."""
    rows = C.load_rows()
    src = hashlib.sha256(b"".join((HERE.parents[2] / f).read_bytes()
                                  for f in ("own_model.py", "news.py", "status.py"))).hexdigest()[:16]
    sig = (f"{len(rows)}|{sum(1 for r in rows if r.get('actual') is not None)}|{OM.NEW_FIELDS}|{OM.FIELDS_VERSION}"
           f"|{src}")
    import derived_kdef
    sig += derived_kdef.state() and f"|kdef:{derived_kdef.state()}"   # as own_model_eval.augmented_rows
    for path in (E.CACHE / "own_model_rows.json.gz", OUT / "own_model_rows.json.gz"):
        if path.exists():
            got = json.loads(gzip.decompress(path.read_bytes()))
            if got.get("sig") == sig:
                log(f"rows from {path}")
                return got["rows"]
    t = time.time()
    hist, ids, by = E.history_from_cache(), E.sleeper_to_gsis(), {}
    for r in rows:
        by.setdefault((r["season"], r["week"]), []).append(r)
    for _, rs in sorted(by.items()):
        OM.add_fields(rs, hist, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
    log(f"om_* fields added ({time.time() - t:.0f}s)")
    (OUT / "own_model_rows.json.gz").write_bytes(gzip.compress(json.dumps({"sig": sig, "rows": rows}).encode(), 3))
    return rows


class Ctx:
    def __init__(self):
        self.rows = rows_private()
        self.D = C.Data(self.rows, C.opponents())
        self.cols = E.Cols(self.D)


def refields(R, settings) -> dict:
    saved = {k: getattr(OM, k) for k in settings}
    hist, ids = E.history_from_cache(), E.sleeper_to_gsis()
    for k, v in settings.items():
        setattr(OM, k, v)
    try:
        rows, by = [dict(r) for r in R.rows], {}
        for r in rows:
            by.setdefault((r["season"], r["week"]), []).append(r)
        for rs in by.values():
            OM.add_fields(rs, hist, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
    finally:
        for k, v in saved.items():
            setattr(OM, k, v)
    clean = [OM.clean_row(r) for r in rows]
    return {n: np.array([OM.value(r, n) for r in clean], float) for n in dict.fromkeys(OM.NEW_FIELDS)}


def fname(name):
    return name.replace("/", "_").replace(" ", "_")


_R = None


def one(name):
    t = time.time()
    R = _R
    fam, settings = VARIANTS[name]
    try:
        ov = refields(R, settings)
    except ZeroDivisionError as e:      # a value the code cannot run at (reported as such)
        print(f"{name}: NOT RUNNABLE ({e!r})", flush=True)
        (OUT / f"failed_{fname(name)}.txt").write_text(repr(e))
        return name
    # which model inputs moved, by position (the Blend's store reads the same fields)
    moved = {}
    for p in OM.POSITIONS:
        m = R.D.pos == p
        ch = [n for n in ov if not np.array_equal(np.nan_to_num(ov[n][m], nan=-9e9),
                                                  np.nan_to_num(R.cols.col(n)[m], nan=-9e9))]
        moved[p] = {"inputs": sorted(set(ch) & set(OM.FEATURES[p])), "fields": len(ch)}
    cols = E.Cols.__new__(E.Cols)
    cols.D, cols.clean, cols.cache = R.cols.D, R.cols.clean, dict(R.cols.cache)
    cols.cache.update(ov)
    pos = tuple(p for p in OM.POSITIONS if moved[p]["inputs"])
    pred = np.load(OUT / "base.npy").copy()
    if pos:
        got = E.walk(R.D, cols, lambda p: OM.FEATURES[p], positions=pos)
        k = np.isin(R.D.pos, pos) & ~np.isnan(got)
        pred[k] = got[k]
    np.save(OUT / f"pred_{fname(name)}.npy", pred)
    (OUT / f"moved_{fname(name)}.json").write_text(json.dumps(moved))
    print(f"{name}: walked {pos} ({time.time() - t:.0f}s)", flush=True)
    return name


def main():
    global _R
    OUT.mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[1]
    if cmd == "table":
        import table
        return table.main(OUT)
    _R = Ctx()
    if cmd == "base":
        t = time.time()
        base = E.walk(_R.D, _R.cols, lambda p: OM.FEATURES[p])
        np.save(OUT / "base.npy", base)
        print(f"control walked ({time.time() - t:.0f}s)")
        return
    names = sys.argv[2:] or list(VARIANTS)
    names = [n for n in names if not (OUT / f"pred_{fname(n)}.npy").exists()]
    reg = P.Registry(REG)
    for fam, grid in GRIDS.items():     # each family's primary: the nested pick, registered before any grid score
        if reg.primary(fam) is None:
            reg.register(fam, f"{fam}: nested pick", f"grid {grid}, today {TODAY[fam]}; per position, each test "
                         "season 2022-26 scored at the grid value with the lowest equal-season-weight MAE over the "
                         "seasons before it (2021 on); primary = that path against today's value, paired, clustered "
                         "by team-game; adopted only under protocol.verdict, 2026 not worse", primary=True)
    for n in names:
        fam, st = VARIANTS[n]
        if reg.entry(fam, n) is None:
            reg.register(fam, n, json.dumps(st, sort_keys=True), primary=False)
    with mp.get_context("fork").Pool(int(os.environ.get("STAGE11_PROCS", "4"))) as pool:
        for _ in pool.imap_unordered(one, names):
            pass


if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parent))
    main()
