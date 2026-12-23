"""Redo R4 (reports/redo_r4_base_priors.md, reports/derivation_protocol.md): the Base priors derived by cell.

    python scripts/dev/r4/run.py vars      # the extended grids (Stage 11's walks are reused, the new values walked)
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
REFINE = {}     # family -> extra values, filled only after the first read (registered as such)
TODAY = dict(S.TODAY, COND_CORE=1.0)
# The cell each prior binds in (the targeted rows of its sound-path verdict), stated before any score.
BOUND = {"SHRINK_K": "early", "PREV_W": "early", "PRIOR_PPG": "early", "PPC_PPT": "lowvol", "COND_K": "mate_out",
         "COND_CORE": "mate_out", "PART_N": "mate_out"}


def vname(fam, v):
    if fam == "PRIOR_PPG":
        return f"PRIOR_PPG x{v:g}", {"PRIOR_PPG": S.scale(OM.PRIOR_PPG, v)}
    if fam == "PPC_PPT":
        return f"PPC/PPT x{v:g}", {"PPC_PRIOR": S.scale(OM.PPC_PRIOR, v), "PPT_PRIOR": S.scale(OM.PPT_PRIOR, v)}
    if fam == "COND_CORE":
        return f"COND_CORE x{v:g}", {"COND_CORE_TGT": 0.10 * v, "COND_CORE_CAR": 0.30 * v}
    return f"{fam}={v:g}", {fam: v}


def grid(fam):
    return sorted(set(GRIDS[fam]) | set(REFINE.get(fam, [])))


for _fam in GRIDS:
    for _v in grid(_fam):
        if _v != TODAY[_fam]:
            _n, _st = vname(_fam, _v)
            S.VARIANTS.setdefault(_n, (_fam, _st))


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


def main():
    S.OUT.mkdir(parents=True, exist_ok=True)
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
