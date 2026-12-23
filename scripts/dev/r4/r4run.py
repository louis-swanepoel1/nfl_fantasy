"""Redo R4 (reports/redo_r4_base_priors.md, reports/derivation_protocol.md): the Base priors derived by cell.

    python scripts/dev/r4/r4run.py proxy     # LEVEL_K and FORM_HL (Blend-only): Base + the fields as inputs
    python scripts/dev/r4/r4run.py vars      # the extended grids (Stage 11's walks are reused, the new values walked)
    python scripts/dev/r4/cells.py         # readings per constant x position x cell, the interaction tests, the table

Offline, numpy. Reads .cache and Stage 11's saved walks (copied to R4_OUT), writes only under R4_OUT and
reports/registry/. Stage 11's machinery (scripts/dev/stage11/run.py) is used as is: a variant is own_model with one
module constant changed, every om_* field re-made, the Base model refitted each week on earlier weeks. Not read by
any build."""
from __future__ import annotations

import json
import multiprocessing as mp
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE.parents[1] / "stage11"))
os.environ["STAGE11_OUT"] = os.environ.get("R4_OUT", "/tmp/r4/s11")

import own_model as OM  # noqa: E402
import protocol as P  # noqa: E402
import run as S  # noqa: E402  (Stage 11)

REG = S.E.ROOT / "reports" / "registry" / "redo_r4_base_priors.jsonl"
# Protocol 3: at least 7 points, extended past both of Stage 11's edges (refined after the first read, see REFINE).
GRIDS = {
    "SHRINK_K": [0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 4.5, 6.0, 9.0, 13.0, 18.0],
    "PREV_W": [0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 1.0, 1.25, 1.5],
    "COND_K": [0.375, 0.75, 1.5, 2.0, 3.0, 4.5, 6.0, 9.0, 13.0, 18.0],
    "PART_N": [1, 2, 3, 4, 5, 6, 8, 10, 12, 16],
    "PRIOR_PPG": [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0],
    "PPC_PPT": [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0],
    "COND_CORE": [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0],
}
# Blend-only constants (no Base input reads them; the Blend's store builds p_lvl_* and p_form_* on them). Judged by
# a PROXY: the Base model with the fields added as inputs (EXTRAS), its own control at today's value. An estimate of
# the direction and the size only; the Blend's verdict needs rebuilt stores (a FIELDS_VERSION bump).
PROXY = {
    "LEVEL_K": [0.25, 0.5, 1.0, 2.0, 3.0, 6.0, 9.0],
    "FORM_HL": [0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0],      # a scale on the half-lives (1, 2, 3, 4)
}
EXTRAS = {"LEVEL_K": ["om_pl", "om_pl_rel"],
          "FORM_HL": [f"om_{k}{h}" for k in ("ewp", "ewt", "ewc") for h in OM.FORM_HL]}
PROXY_POS = ("RB", "WR", "TE")
REFINE = {"PREV_W": [0.0625, 0.1875, 0.3125], "COND_K": [0.09, 0.1875], "PRIOR_PPG": [0.0, 0.125], "PPC_PPT": [0.125, 3.0, 4.0],
          "SHRINK_K": [2.5], "PART_N": [9, 24]}     # round 2 (after the first read): edges extended, optima refined
TODAY = dict(S.TODAY, COND_CORE=1.0, LEVEL_K=1.0, FORM_HL=1.0)
# The cell each prior binds in (the targeted rows of its sound-path verdict), stated before any score.
BOUND = {"SHRINK_K": "early", "PREV_W": "early", "PRIOR_PPG": "early", "PPC_PPT": "lowvol", "COND_K": "mate_out",
         "COND_CORE": "mate_out", "PART_N": "mate_out", "LEVEL_K": "early", "FORM_HL": "early"}


def _ew_scaled(f):
    ew = OM._ew

    def scaled(vals, hl, wts=None, prior=0.0, k=0.0):
        # only the form inputs call _ew with one game of prior (k = 1.0); the usage half-lives pass none
        return ew(vals, hl * f if k == 1.0 else hl, wts, prior, k)
    return scaled


def vname(fam, v):
    if fam == "FORM_HL":
        return f"proxy FORM_HL x{v:g}", {"_ew": _ew_scaled(v)}
    if fam == "LEVEL_K":
        return f"proxy LEVEL_K={v:g}", {"LEVEL_K": v}
    if fam == "PRIOR_PPG":
        return f"PRIOR_PPG x{v:g}", {"PRIOR_PPG": S.scale(OM.PRIOR_PPG, v)}
    if fam == "PPC_PPT":
        return f"PPC/PPT x{v:g}", {"PPC_PRIOR": S.scale(OM.PPC_PRIOR, v), "PPT_PRIOR": S.scale(OM.PPT_PRIOR, v)}
    if fam == "COND_CORE":
        return f"COND_CORE x{v:g}", {"COND_CORE_TGT": 0.10 * v, "COND_CORE_CAR": 0.30 * v}
    return f"{fam}={v:g}", {fam: v}


def grid(fam):
    return sorted(set({**GRIDS, **PROXY}[fam]) | set(REFINE.get(fam, [])))


def proxy_one(name):
    """A proxy walk: Base's inputs plus the family's extra fields, under the variant's setting (RB, WR, TE)."""
    import time
    import numpy as np
    t = time.time()
    fam, settings = S.VARIANTS[name]
    R = S._R
    ov = S.refields(R, settings) if settings else {}
    cols = S.E.Cols.__new__(S.E.Cols)
    cols.D, cols.clean, cols.cache = R.cols.D, R.cols.clean, dict(R.cols.cache)
    cols.cache.update(ov)
    moved = sorted(n for n in ov if not np.array_equal(np.nan_to_num(ov[n], nan=-9e9),
                                                       np.nan_to_num(R.cols.col(n), nan=-9e9)))
    got = S.E.walk(R.D, cols, lambda p: OM.FEATURES[p] + [x for x in EXTRAS[fam] if x not in OM.FEATURES[p]],
                   positions=PROXY_POS)
    np.save(S.OUT / f"pred_{S.fname(name)}.npy", got)
    (S.OUT / f"moved_{S.fname(name)}.json").write_text(json.dumps(moved))
    print(f"{name}: proxy walked, fields moved {moved} ({time.time() - t:.0f}s)", flush=True)
    return name


for _fam in list(GRIDS) + list(PROXY):
    for _v in grid(_fam):
        if _v != TODAY[_fam] or _fam in PROXY:
            _n, _st = vname(_fam, _v)
            S.VARIANTS.setdefault(_n, (_fam, {} if _fam in PROXY and _v == TODAY[_fam] else _st))


def register_proxy():
    reg = P.Registry(REG)
    for fam in PROXY:
        if reg.primary(fam) is None:
            reg.register(fam, f"{fam}: proxy, derived per position", (
                f"Blend-only constant (grid {PROXY[fam]}, today {TODAY[fam]}; FORM_HL as a scale on (1, 2, 3, 4)). "
                f"PROXY: the Base model with {EXTRAS[fam]} added as inputs, walked rolling-origin at RB, WR, TE; the "
                "control is the same model at today's value. Readings, cells and the interaction test as the Base "
                "priors' entry. A proxy can propose a value and say whether a store rebuild is worth running; it "
                "cannot adopt (the Blend's members must be refitted on rebuilt stores)."), primary=True)
        for v in grid(fam):
            n, st = vname(fam, v)
            if reg.entry(fam, n) is None:
                reg.register(fam, n, f"proxy walk at {v:g}", primary=False)


def proxy():
    register_proxy()
    names = [vname(f, v)[0] for f in PROXY for v in grid(f)]
    names = [n for n in names if not (S.OUT / f"pred_{S.fname(n)}.npy").exists()]
    print("proxy walks:", names, flush=True)
    if not names:
        return
    S._R = S.Ctx()
    with mp.get_context("fork").Pool(int(os.environ.get("STAGE11_PROCS", "4"))) as pool:
        for _ in pool.imap_unordered(proxy_one, names):
            pass


def register():
    reg = P.Registry(REG)
    for fam in GRIDS:
        if reg.primary(fam) is None:
            reg.register(fam, f"{fam}: derived per position, by cell", (
                f"grid {GRIDS[fam]} (today {TODAY[fam]}; refined at half the step around the optimum after the first "
                "read). Per position, readings on 2021-25 only (2026 held out): nested walk-forward pick, pooled "
                "optimum with a team-game bootstrap interval, plateau centre (median of the grid values within 1 SE "
                "of the best). PROPOSED VALUE = the plateau centre when the plateau holds half the grid or more "
                "(flat), else the 2021-25 nested pick. Cells: early (his first 4 games of a season), rookie, new "
                "team, back from 2+ missed games, low volume (control number under 6), starters (top 24 of his "
                "position that week on the control number), week bands 1-6/7-12/13-17, teammate out. A cell under "
                "300 graded rows borrows the position's value. A cell keeps its own value only if its optimum "
                "differs from the position's by more than 2 SE of the difference (joint bootstrap, log scale). "
                f"Primary = the proposed value against today's on 2021-26, sound path: pooled, 2026 (held out) and "
                f"targeted rows ({BOUND[fam]}) z all >= -1; Base MAE, paired, clustered by team-game; pick-right "
                "reported beside it."), primary=True)
    for fam in GRIDS:
        for v in grid(fam):
            n, st = vname(fam, v)
            if v != TODAY[fam] and reg.entry(fam, n) is None:
                reg.register(fam, n, json.dumps(st, sort_keys=True), primary=False)


def joint():
    """The switch itself, walked: every derived value on together (own_model.DERIVED_R4), and one value alone, which
    must reproduce that family's own walk at its position exactly (the wiring check)."""
    import numpy as np
    S.VARIANTS["R4 joint"] = ("R4", {"DERIVED_R4": True})
    S.VARIANTS["R4 only PREV_W WR"] = ("R4", {"DERIVED_R4": True, "R4_VALUES": {"PREV_W": {"WR": 0.25}}})
    S.VARIANTS["R4 only PART_N WR"] = ("R4", {"DERIVED_R4": True, "R4_VALUES": {"PART_N": {"WR": 12}}})
    S.VARIANTS["R4 only COND_CORE RB"] = ("R4", {"DERIVED_R4": True, "R4_VALUES": {"COND_CORE": {"RB": 1.25}}})
    reg = P.Registry(REG)
    if reg.primary("R4") is None:
        reg.register("R4", "R4 joint", "own_model.DERIVED_R4 on with R4_VALUES as committed (every derived value that "
                     "passed on its own), walked as one variant against today's constants: Base MAE per position, "
                     "pooled 2021-26, 2026, early rows; the switch-on recommendation needs z >= -1 on all three at "
                     "each position it moves.", primary=True)
    names = [n for n in S.VARIANTS if n.startswith("R4 ") and not (S.OUT / f"pred_{S.fname(n)}.npy").exists()]
    S._R = S.Ctx()
    with mp.get_context("fork").Pool(4) as pool:
        for _ in pool.imap_unordered(S.one, names):
            pass
    D, base = S._R.D, np.load(S.OUT / "base.npy")
    for n, ref, pos in (("R4 only PREV_W WR", "PREV_W=0.25", "WR"), ("R4 only PART_N WR", "PART_N=12", "WR"),
                        ("R4 only COND_CORE RB", "COND_CORE x1.25", "RB")):
        a, b = np.load(S.OUT / f"pred_{S.fname(n)}.npy"), np.load(S.OUT / f"pred_{S.fname(ref)}.npy")
        m = (D.pos == pos) & ~np.isnan(a) & ~np.isnan(b)
        o = (D.pos != pos) & ~np.isnan(a) & ~np.isnan(base)
        print(f"wiring check {n}: {pos} rows {int(m.sum())}, largest difference from the family's own walk "
              f"{float(np.abs(a[m] - b[m]).max()):.2e}; other positions against today's {float(np.abs(a[o] - base[o]).max()):.2e}")
    j = np.load(S.OUT / "pred_R4_joint.npy")
    cells_early = np.nan_to_num(S._R.cols.col("om_g"), nan=9) < 4
    for pos in ("RB", "WR", "TE"):
        t = S.E.by_pos_season(D, base, j, positions=(pos,))[pos]
        e = S.E.by_pos_season(D, base, j, positions=(pos,), mask=cells_early)[pos]["pooled"]
        y = t["seasons"].get(2026, {})
        print(f"joint {pos}: pooled {100 * t['pooled']['pct']:+.2f}% (z {t['pooled']['z']}); 2026 {100 * (y.get('pct') or 0):+.2f}% "
              f"(z {y.get('z')}); early {100 * (e['pct'] or 0):+.2f}% (z {e['z']}); seasons "
              + " ".join(f"{s}:{100 * (d.get('pct') or 0):+.2f}" for s, d in t["seasons"].items()))


def main():
    S.OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1:2] == ["joint"]:
        return joint()
    if sys.argv[1:2] == ["proxy"]:
        return proxy()
    register()
    names = [vname(f, v)[0] for f in GRIDS for v in grid(f) if v != TODAY[f]]
    names = [n for n in names if not (S.OUT / f"pred_{S.fname(n)}.npy").exists()
             and not (S.OUT / f"failed_{S.fname(n)}.txt").exists()]
    print("to walk:", names, flush=True)
    if not names:
        return
    S._R = S.Ctx()
    with mp.get_context("fork").Pool(int(os.environ.get("STAGE11_PROCS", "4"))) as pool:
        for _ in pool.imap_unordered(S.one, names):
            pass


if __name__ == "__main__":
    main()
