"""QB priors derived (reports/derive_qb_priors.md, reports/derivation_protocol.md; inventory row 12).

    QBP_OUT=<scratch> python scripts/dev/stage11/run.py base        # the control walk (Stage 11's, STAGE11_OUT=QBP_OUT)
    QBP_OUT=<scratch> python scripts/dev/qbpriors/qbrun.py vars       # register, then walk every grid value not walked
    QBP_OUT=<scratch> python scripts/dev/qbpriors/qbrun.py joint      # the switch (own_model.DERIVED_QB) walked + wiring check
    QBP_OUT=<scratch> python scripts/dev/qbpriors/cells.py          # readings, cells, verdicts, the report's tables

own_model's QB priors (History._all_starts, qb_prior, qb_index). Stage 11's machinery as is: a variant is own_model
with one module constant changed, every om_* field re-made from history, the Base model refitted each week on earlier
weeks (rolling origin 2021-26), scored against today's value on identical rows. Offline, numpy. Reads .cache, writes
only under QBP_OUT and reports/registry/. Not read by any build."""
from __future__ import annotations

import json
import multiprocessing as mp
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(1, str(HERE.parents[1] / "stage11"))
os.environ["STAGE11_OUT"] = os.environ.get("QBP_OUT", "/tmp/qbpriors")

import own_model as OM  # noqa: E402
import protocol as P  # noqa: E402
import run as S  # noqa: E402  (Stage 11)

REG = S.E.ROOT / "reports" / "registry" / "derive_qb_priors.jsonl"
TODAY = {"QB_K": 8.0, "QB_K_CR": 120.0, "QB_DECAY": 0.75, "QB_MAX_STARTS": 50, "QB_PRIOR_STARTS": 8,
         "QB_MIN_ATT": 10, "QB_START_SHARE": 0.8}
# Protocol 3: at least 7 points around today's value, wide enough that the curve can fall on both sides. REFINE is
# round 2 (after the first read: edges extended, the optimum refined at half the step); registered when added.
GRIDS = {
    "QB_K": [1.0, 2.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0, 40.0],
    "QB_K_CR": [15.0, 30.0, 60.0, 90.0, 120.0, 180.0, 240.0, 480.0, 960.0],
    "QB_DECAY": [0.25, 0.4, 0.5, 0.625, 0.75, 0.875, 1.0],          # 1.0 = an old start counts as a new one (the bound)
    "QB_MAX_STARTS": [8, 12, 17, 25, 34, 50, 75, 100, 1000],        # 1000 = every start he has made
    "QB_PRIOR_STARTS": [2, 4, 6, 8, 12, 16, 24, 1000],              # 1000 = every start of his draft group
    "QB_MIN_ATT": [1, 5, 10, 15, 20, 25, 30],
    "QB_START_SHARE": [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0],         # 1.0 = he threw every pass (the bound)
}
REFINE: dict = json.loads(os.environ.get("QBP_REFINE", "{}")) or {}
REFINE_FILE = HERE.parent / "refine.json"
if REFINE_FILE.exists():
    REFINE = {**json.loads(REFINE_FILE.read_text()), **REFINE}
SOUND = ("how much a QB's own record counts against his draft group's is a quantity the data can measure where it "
         "binds: the weeks the expected starter is not the QB behind the team's recent games")


MOVERS, MOVERS_AT = "joint of the three that move", {"QB_K": 6.0, "QB_START_SHARE": 0.55, "QB_MIN_ATT": 15}


def vname(fam, v):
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
            reg.register(fam, f"{fam}: derived, by cell", (
                f"own_model.{fam}, grid {GRIDS[fam]} (today {TODAY[fam]}; refined at half the step around the optimum "
                "and extended past an edge after the first read). One value for RB, WR and TE together (the constant "
                "shapes the QB's index, which every receiver of his team reads); position is a cell. Harness: "
                "scripts/dev/stage11/run.py (own_model_eval.walk, rolling origin 2021-26, the Base model refitted "
                "each week on earlier weeks), rows = own_model_eval's graded RB/WR/TE player-weeks; QB, K and DEF "
                "rows scored too wherever one of their inputs moves. Objective: Base MAE (the Blend serves RB, WR "
                "and TE and reads the same fields: a served verdict needs rebuilt stores), pick-right on all and "
                "on close pairs (pairwise.py) beside it. Readings on 2021-25 only (2026 held out): nested "
                "walk-forward pick, pooled optimum with a team-game bootstrap interval, plateau centre (the median "
                "grid value within 1 SE of the best). DERIVED VALUE = the plateau centre when the plateau holds "
                "half the grid or more (flat), else the 2021-25 nested pick. Cells: QB-change weeks (om_qchg: the "
                "expected starter started none of the games behind the team's recent numbers), new QB (the expected "
                "starter has under 8 earlier starts) against veteran, week bands 1-6/7-12/13-17, starters (top 24 "
                "of the position that week on today's number) against the rest, and each position. A cell under "
                "300 graded rows borrows the pooled value; a cell keeps its own value only if its optimum differs "
                "from the pooled one by more than 2 SE of the difference (joint team-game bootstrap, log scale). "
                "Primary = the derived value against today's on 2021-26 through protocol.verdict, sound path: "
                "pooled, 2026 (held out) and targeted rows (QB-change weeks) z all >= -1; not a grid edge; seasons "
                "at equal weight, paired, clustered by team-game. Expected realised gain = pooled x "
                "protocol.REALISED."), primary=True)
        for v in grid(fam):
            n, st = vname(fam, v)
            if v != TODAY[fam] and reg.entry(fam, n) is None:
                reg.register(fam, n, json.dumps(st, sort_keys=True), primary=False)
    if reg.primary("DERIVED_QB") is None:
        reg.register("DERIVED_QB", "DERIVED_QB joint", (
            "every derived value that passed on its own, on together (own_model.DERIVED_QB), walked as one variant "
            "against today's constants; same rows, objective and bars (pooled, 2026, QB-change rows z >= -1, "
            "RB+WR+TE together and each position reported). If the joint fails where the singles pass, the joint is "
            "not recommended and the largest single is named instead. One value alone must reproduce that family's "
            "own walk exactly (the wiring check)."), primary=True)


def pool(names):
    names = [n for n in names if not (S.OUT / f"pred_{S.fname(n)}.npy").exists()
             and not (S.OUT / f"failed_{S.fname(n)}.txt").exists()]
    print("to walk:", names, flush=True)
    if not names:
        return
    S._R = S.Ctx()
    with mp.get_context("fork").Pool(int(os.environ.get("STAGE11_PROCS", "2"))) as p:
        for _ in p.imap_unordered(S.one, names):
            pass


def joint():
    import numpy as np
    vals = dict(OM.QB_VALUES)
    S.VARIANTS["DERIVED_QB joint"] = ("DERIVED_QB", {"DERIVED_QB": True})
    singles = []
    for k, v in vals.items():
        n = f"DERIVED_QB only {k}"
        S.VARIANTS[n] = ("DERIVED_QB", {"DERIVED_QB": True, "QB_VALUES": {k: v}})
        singles.append((n, vname(k, v)[0]))
    S.VARIANTS["DERIVED_QB off"] = ("DERIVED_QB", {"DERIVED_QB": False})
    S.VARIANTS[MOVERS] = ("DERIVED_QB", dict(MOVERS_AT))
    register()
    reg = P.Registry(REG)
    if reg.entry("DERIVED_QB", MOVERS) is None:
        reg.register("DERIVED_QB", MOVERS, "diagnostic: the three priors whose curves are not level end to end, each at "
                     f"its own derived reading together ({json.dumps(MOVERS_AT)}), against today's; same rows and bars. "
                     "Never adopted from here.", primary=False)
    pool(["DERIVED_QB joint", "DERIVED_QB off", MOVERS] + [n for n, _ in singles])
    base = np.load(S.OUT / "base.npy")
    off = np.load(S.OUT / "pred_DERIVED_QB_off.npy")
    k = ~np.isnan(base) & ~np.isnan(off)
    print(f"wiring check, switch off against today's walk: largest difference {float(np.abs(off[k] - base[k]).max()):.2e}")
    for n, ref in singles:
        f = S.OUT / f"pred_{S.fname(ref)}.npy"
        if not f.exists():
            print(f"wiring check {n}: no family walk at that value ({ref})")
            continue
        a, b = np.load(S.OUT / f"pred_{S.fname(n)}.npy"), np.load(f)
        k = ~np.isnan(a) & ~np.isnan(b)
        print(f"wiring check {n}: largest difference from {ref} {float(np.abs(a[k] - b[k]).max()):.2e}")


def main():
    S.OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1:2] == ["joint"]:
        return joint()
    if sys.argv[1:2] == ["register"]:
        return register()
    register()
    only = sys.argv[2:]
    pool([vname(f, v)[0] for f in GRIDS if not only or f in only for v in grid(f) if v != TODAY[f]])


if __name__ == "__main__":
    main()
