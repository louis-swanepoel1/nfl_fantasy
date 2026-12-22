"""The blend's weekly training job (offline: numpy, scipy, scikit-learn, LightGBM from .cache/venv; never imported
by the build). The owner's decisions of 6 Dec 2026 (reports/foundation_wirein.md):

  WR  E4+s: (L2 + M1) / 2, then the walk-forward median shift. This week, a row with a fresh weekly scrape
      (own_model.rank_fresh): R3, (1 - w) x (L2 + M1) / 2 + w x R3m at the learned weight (RANK_WEIGHT,
      rank_weight), then R3's own shift (owner, 7 Dec 2026; reports/wr_rank_member_build.md).
  TE  E6 + the weekly-rank member (R3): (champion + L2 + M1 + R3m) / 4, then the shift; a row with no usable
      weekly scrape takes the rank-free recipe E6+s (its own shift).
  RB  this week: E3 + the rank-only member (R3): three context stacks (lead back, early season, low number), each
      a LAD simplex stack per side over [champion, the season's family picks, R3m], then the shift; a row with no
      usable scrape takes E3+s (the rank-free stacks, their own shift). Later weeks (and the fallback): E6+s.
  Mean (the page's sums): the unshifted number + the champion's mean - median for the row, floored at 0.

    .cache/venv/bin/python scripts/train_blend.py fit POS SEASON WEEK [--out DIR]   # one export
    .cache/venv/bin/python scripts/train_blend.py parity SEASON W0 W1 [POS ...]       # exports + parity table
    .cache/venv/bin/python scripts/train_blend.py current SEASON WEEK                 # data/models/blend_<pos>/
    .cache/venv/bin/python scripts/train_blend.py freeze [POS ...]                    # once: units -> keyed series
    .cache/venv/bin/python scripts/train_blend.py extend POS SEASON WEEK              # after a week's games
    .cache/venv/bin/python scripts/train_blend.py check POS SEASON WEEK               # walk-forward coverage only
    .cache/venv/bin/python scripts/train_blend.py guards SEASON WEEK [POS ...]        # add the drift guards, no refit

An export "as of (season, week)" is fitted on graded rows before that week, exactly as the bake-off's walk-forward
fitted the number for that week: each member at its registered refit (L2, the champion, R3m and A4's state weekly;
M1, L3, H1, H5 at the 4-week block's first week), the hyperparameters each season chose on its tuning seasons, the
stack weights on the last 6,000 earlier graded rows of the members' own walk-forward numbers, the shift constant on
every earlier graded row of the recipe's own walk-forward numbers.

Walk-forward series. The bake-off's stored units (.cache/bakeoff, .cache/bakeoff_ranks) index matrix rows by
position, so they are only valid on the matrix they were built on. `freeze` copies them once, keyed by (season,
week, player), into .cache/blend/wf/<pos>.json.gz; from then on that keyed file is the only source (the matrix can
be rebuilt with new weeks). Each week, once its games are in the store and the matrix is rebuilt, `extend POS S W`
fits the export as of (S, W) (exactly the one the live build used that week), scores week W's graded rows with
the scorer and appends every member and series the next fits read (members, unshifted recipe series). `fit`
refuses (WalkForwardGap) when the series miss any graded row before its week, or when the matrix has no graded
rows for the week before: never silently stale. Restartable (a week already in the file is skipped) and
deterministic (sorted keys, gzip mtime 0).

Rows come from the bake-off matrix (`--root`, default .cache/bakeoff: built from the feature store by
scripts/dev/bakeoff/data.py and proven identical to a fresh build in Phase 4). The rank columns come from
scripts/ecr_hist.py through the ranks test's feats (never the store). Deterministic: same inputs, byte-identical
export (sorted keys, gzip mtime 0, single-threaded fits, fixed seeds). The live exports are folders, one uncompressed
file per member (blend_model.save), so git deltas them and block members do not change between blocks.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import sys
import time
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
BAKE = SCRIPTS / "dev" / "bakeoff"
for _p in (SCRIPTS, BAKE, BAKE / "ranks"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import blend_model as BM  # noqa: E402
import data as D  # noqa: E402
import engines as E  # noqa: E402
import run as R  # noqa: E402

FORMAT = BM.FORMAT
MODELS = ROOT / "data" / "models"
WORK = ROOT / ".cache" / "blend"
RANKS = ROOT / ".cache" / "bakeoff_ranks"
STACK_ROWS = 6000
STACK_MIN = 300
SHIFT_MIN = 300
TARGETS = D.TARGETS
REFIT_4W = R.REFIT_4W
SPLITS = ("lead", "early", "low")
# The rank member at a learned weight (WR; reports/wr_rank_member_build.md, research_ranks_back.md section 4 form
# (c)): this week's number on a row with a fresh weekly scrape is (1 - w) x (L2 + M1)/2 + w x R3m, with
# w = clip(a + b x [season >= from_season], 0, max): (a, b) on a `step` grid, refitted each week on every earlier
# graded row (rank_weight). The season term is the owner's (7 Dec 2026: "they were wrong on wr's, we can adjust for a
# specific season and reduce their weight slightly"): the experts' WR ranks carry about half the weight from 2025.
# form "fixed": the documented fallback (b), w = `fixed` in every season. A row whose scrape is stale or missing
# (own_model.rank_fresh) takes the rank-free recipe and its own shift: exactly the number without the member.
RANK_WEIGHT = {"WR": {"form": "season", "from_season": 2025, "max": 0.5, "step": 0.025, "fixed": 0.25}}
RANK_BACKFILL = "scripts/dev/wrrank/backfill.py"     # adds R3m and R3 to a walk-forward file that lacks them


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def fw_of(w):
    """The 4-week block's refit week for week w."""
    return max(c for c in REFIT_4W if c <= w)


# ----------------------------------------------------------------------------------------------- inputs
class WalkForwardGap(RuntimeError):
    """A fit's walk-forward inputs (or the matrix) do not cover every graded row before the fit week."""


WF_FORMAT = 1
WF_NAMES = ("L2", "M1", "L3", "A4", "H1", "H5", "R3m", "E3", "E4", "E6", "R3")   # every series a fit can read


def wf_key(s, w, pid):
    return f"{int(s)}|{int(w)}|{pid}"


def wf_inputs(st) -> tuple:
    """The extra input columns (blend_model.INPUT_EXTRA) the walk-forward file's numbers were fitted with: its
    "inputs" tag ({"extra": [...]}); a file without one (the bake-off's frozen units) has none."""
    return tuple((st or {}).get("inputs", {}).get("extra", ()))


def check_inputs(I):
    """Raises WalkForwardGap when the matrix lacks the position's extra input columns or the walk-forward file was
    fitted without them (its numbers would mix two designs in the shift and the stacks)."""
    want = tuple(BM.INPUT_EXTRA.get(I.pos, ()))
    if not want:
        return
    miss = [c for c in want if c not in I.M.ci]
    if miss:
        raise WalkForwardGap(f"{I.pos}: the matrix lacks the input columns {miss}: rebuild the feature store's legacy "
                             f"group and the matrices (train_weekly.py steps store, matrices)")
    st = I.store()
    why = BM.wf_input_problem(st, I.pos) if st is not None else None
    if why:
        raise WalkForwardGap(f"{I.pos}: the walk-forward file {I.wf_file()} was {why}: rebuild it from scratch "
                             f"({BM.rebuild_tool(I.pos)})")


class Inputs:
    """Everything one position's fits read: the matrix, the legacy values, the rank columns, the walk-forward series.
    wf_dir: where the keyed walk-forward file lives (default .cache/blend/wf); without that file, the bake-off's
    units (valid only on the matrix they were built on)."""

    def __init__(self, pos, root=None, wf_dir=None):
        self.pos = pos
        self.root = Path(root) if root else D.OUT
        self.M = D.Mat(pos, self.root)
        self.wf_dir = Path(wf_dir) if wf_dir else WORK / "wf"
        self._legacy = None
        self._ranks = None
        self._wf = {}
        self._store = None

    def wf_file(self):
        return self.wf_dir / f"{self.pos}.json.gz"

    def store(self):
        """The keyed walk-forward file ({"series": {name: {key: value}}, "weeks": {...}}), or None."""
        if self._store is None and self.wf_file().exists():
            self._store = json.loads(gzip.decompress(self.wf_file().read_bytes()))
            if self._store.get("format") != WF_FORMAT or self._store.get("pos") != self.pos:
                raise WalkForwardGap(f"{self.wf_file()}: format/position mismatch")
        return self._store

    def legacy(self):
        if self._legacy is None:
            import own_model as OM
            self._legacy = E.legacy_values(self.M, sorted(set(self.M.legacy) | set(OM.rank_free(self.pos)) | {"qb_own"}))
        return self._legacy

    def ranks(self):
        """(R, cols): the weekly-rank columns of every matrix row (ranks/feats.py). The bake-off's file when it is
        aligned with the matrix, else this job's own copy (.cache/blend/ranks/), built when the matrix changed
        (the bake-off's files are never rewritten)."""
        if self._ranks is None:
            import feats as F
            own = WORK / "ranks"
            for d in (RANKS, own):
                f = d / f"rk_{self.pos}.npz"
                if f.exists():
                    z = np.load(f)
                    if (np.array_equal(z["season"], self.M.season) and np.array_equal(z["week"], self.M.week)
                            and np.array_equal(z["pid"], self.M.pid)
                            and (self.pos not in RANK_WEIGHT or F.AGE in [str(c) for c in z["cols"]])):
                        self._ranks = z["R"], [str(c) for c in z["cols"]]
                        break
            else:
                keep = F.OUT, D.OUT
                F.OUT, D.OUT = own, self.root       # feats.build reads D.Mat(pos) at D.OUT: this matrix
                try:
                    self._ranks = F.build(self.pos)
                finally:
                    F.OUT, D.OUT = keep
        return self._ranks

    def ranked(self):
        """Rows with a usable weekly scrape (R3m has a number exactly there)."""
        Rr, cols = self.ranks()
        return ~np.isnan(Rr[:, cols.index("ecr_wk_l")])

    def rank_age(self):
        """Days from the weekly scrape each row reads to its game's date (NaN without one): ranks/feats.AGE."""
        import feats as F
        Rr, cols = self.ranks()
        return Rr[:, cols.index(F.AGE)]

    def fresh(self):
        """Rows whose rank member may be served: a usable weekly scrape that passes own_model's freshness gate
        (own_model.rank_fresh, the one rule: RB and WR at most RANK_FRESH_DAYS days old, TE any)."""
        import own_model as OM
        age = self.rank_age()
        return np.array([bool(h) and OM.rank_fresh({"pos": self.pos, OM.ECR_AGE: None if np.isnan(a) else float(a)})
                         for h, a in zip(self.ranked(), age)], bool)

    def served_rank(self):
        """Rows whose rank member a recipe may serve, as the walk-forward series were made: fresh() where the
        position's member is gated in training (RANK_WEIGHT), else every row with a usable scrape (RB's gate is the
        live build's only; TE has none)."""
        return self.fresh() if self.pos in RANK_WEIGHT else self.ranked()

    def split(self, name):
        V, _ = self.legacy()
        if name == "lead":
            return V["om_lead"] >= 0.5
        if name == "early":
            return V["om_g"] < 4
        return np.nan_to_num(self.M.champ, nan=0.0) < 6.0

    # walk-forward series: the keyed file (frozen units + weeks appended by `extend`), else the units
    def wf(self, name):
        if name not in self._wf:
            M = self.M
            st = self.store()
            if name == "champ":         # a matrix column (data.py), filled from the keyed file where a new week lacks it
                out = M.champ.copy()
                if st is not None and "champ" in st["series"]:
                    vals = st["series"]["champ"]
                    for i in np.where(np.isnan(out))[0]:
                        v = vals.get(wf_key(M.season[i], M.week[i], M.pid[i]))
                        if v is not None:
                            out[i] = v
            elif st is not None:
                out = np.full(M.n, np.nan)
                vals = st["series"].get(name, {})
                for i, (s, w, p) in enumerate(zip(M.season, M.week, M.pid)):
                    v = vals.get(wf_key(s, w, p))
                    if v is not None:
                        out[i] = v
            else:
                out = self.units(name)
            self._wf[name] = out
        return self._wf[name]

    def units(self, name):
        """A series from the bake-off's stored units (indexed by matrix row: valid only on the matrix they were built
        on; a unit that indexes past the matrix or into another season is refused)."""
        M = self.M
        out = np.full(M.n, np.nan)
        for s in TARGETS:
            if name in ("R3m", "R3"):
                f = RANKS / name / f"{self.pos}_{s}.npz"
                if not f.exists():
                    continue
                z = np.load(f)
                idx, pred = z["idx"], z["pred"]
            else:
                u = R.load_unit(name, self.pos, s, "final")
                if u is None:
                    continue
                idx, pred = u[0], next(iter(u[1].values()))
            if len(idx) and (idx.max() >= M.n or np.any(M.season[idx] != s)):
                raise WalkForwardGap(f"unit {name} {self.pos} {s} does not fit this matrix (rebuilt since the "
                                     f"bake-off?): freeze before rebuilding the matrix")
            out[idx] = pred
        return out

    def r3_filled(self, mem=None):
        """R3m with a gap read as the mean of the row's other members (the ranks test's fill: the champion and the
        members of the row's own season; WR/TE: L2 and M1)."""
        M = self.M
        rm = self.wf("R3m")
        fill = np.full(M.n, np.nan)
        for s in TARGETS:
            k = M.season == s
            fam = picks(self.pos, s) if self.pos == "RB" else ["L2", "M1"]
            fill[k] = np.mean([self.wf("champ")[k]] + [self.wf(n)[k] for n in fam], 0)
        return np.where(np.isnan(rm), fill, rm)


def picks(pos, season):
    """RB E3's family picks for a season (the stored E3 meta; a season without one needs post.members first)."""
    z = np.load(D.OUT / "E3" / f"{pos}_2026_final.npz")
    mem = {int(k): v for k, v in json.loads(str(z["meta"]))["members"].items()}
    if season not in mem:
        raise SystemExit(f"no E3 family picks for {pos} {season}: run the bake-off's member choice for it first")
    return list(mem[season])


def series_names(pos, season):
    """The walk-forward series a position's recipes are built from."""
    if pos == "WR":
        return {"ranked": "R3", "unranked": "E4", "later": "E4"}
    if pos == "TE":
        return {"ranked": "R3", "unranked": "E6", "later": "E6"}
    return {"ranked": "R3", "unranked": "E3", "later": "E6"}


def wf_needs(pos, s):
    """The walk-forward series fit(pos, s, w) reads, each with whether only ranked rows need it."""
    if pos == "WR":
        return [("E4", False), ("R3m", True), ("R3", False)]
    if pos == "TE":
        return [("E6", False), ("R3", False)]
    fam = picks(pos, s)
    out = [("champ", False), ("L2", False)] + [(n, False) for n in fam if n != "L2"]
    return out + [("R3m", True), ("E3", False), ("R3", False), ("E6", False)]


def coverage(I, s, w):
    """{series: [(season, week, rows missing), ...]} over every graded target-season row before (s, w), plus
    "matrix" when the matrix has no graded rows for the week before w (the store not rebuilt for it)."""
    M = I.M
    gaps = {}
    prev = (s, w - 1) if w > 1 else (s - 1, None)
    has_prev = M.graded & (M.season == prev[0]) & ((M.week == prev[1]) if prev[1] else True)
    if not has_prev.any():
        gaps["matrix"] = [(prev[0], prev[1], 0)]
    base = M.graded & np.isin(M.season, TARGETS) & M.before(s, w)
    for name, ranked_only in wf_needs(I.pos, s):
        k = base & np.isnan(I.wf(name))
        if ranked_only:
            k &= I.served_rank()
        _gap(M, gaps, name, k)
    if I.pos == "RB":           # R3m's fill (rows with no rank): the champion and the row's own season's picks
        nor = base & np.isnan(I.wf("R3m"))
        for t in TARGETS:
            kt = nor & (M.season == t)
            if kt.any():
                for n in picks(I.pos, t):
                    _gap(M, gaps, f"{n} (R3m fill)", kt & np.isnan(I.wf(n)))
    return gaps


def _gap(M, gaps, name, k):
    if k.any():
        sw = sorted(set(zip(M.season[k].tolist(), M.week[k].tolist())))
        gaps.setdefault(name, []).extend((a, b, int((k & (M.season == a) & (M.week == b)).sum())) for a, b in sw)


def check_coverage(I, s, w):
    """Raises WalkForwardGap naming what is missing and what to run."""
    gaps = coverage(I, s, w)
    if not gaps:
        return
    lines = []
    if "matrix" in gaps:
        a, b, _ = gaps.pop("matrix")[0]
        lines.append(f"the matrix has no graded rows for {a} week {b if b else '(last)'}: rebuild the store rows "
                     f"and the matrix (scripts/dev/bakeoff/data.py) for it first")
    weeks = sorted({(a, b) for v in gaps.values() for a, b, _ in v})
    for name, v in sorted(gaps.items()):
        lines.append(f"series {name} misses {sum(n for *_, n in v)} graded rows in {len(v)} weeks, first "
                     f"{v[0][0]} W{v[0][1]}, last {v[-1][0]} W{v[-1][1]}")
    if weeks:
        lines.append("run, in order: " + "; ".join(f"train_blend.py extend {I.pos} {a} {b}" for a, b in weeks[:6])
                     + (" ..." if len(weeks) > 6 else ""))
    if I.pos in RANK_WEIGHT and set(gaps) <= {"R3m", "R3"}:
        lines.append(f"a file written before {I.pos} had a rank member: add the two series to it with "
                     f"{RANK_BACKFILL} (no member is refitted)")
    raise WalkForwardGap(f"{I.pos} as of {s} week {w}: walk-forward inputs incomplete (pass --root .cache/blend/mat "
                         f"if the matrix there is newer): " + " | ".join(lines))


# ----------------------------------------------------------------------------------------------- hyperparameters
CHOSEN = ("L2", "M1", "L3", "L1", "H5")     # the members whose grid point a season chooses on its tuning seasons


def _choose_units(I, name, s, Ms=None):
    """The grid key a season chose on its tuning units (indexed by matrix row: valid on the bake-off's matrix)."""
    if name != "H5":
        return R.choose(name, I.pos, s, I.M)
    import variants as VS
    Ms = Ms or {p: (I.M if p == I.pos else D.Mat(p, I.root)) for p in VS.POOL}
    tot = {}
    for p in VS.POOL:
        for ts in R.tune_seasons(s):
            idx, preds, _ = R.load_unit("H5", p, ts, "tune")
            for kx, v in preds.items():
                tot[kx] = tot.get(kx, 0.0) + float(np.abs(v - Ms[p].y[idx]).sum())
    return min(tot, key=tot.get)


def choose(I, name, s, Ms=None):
    """The season's grid key: the one the keyed walk-forward file froze (the tuning units index matrix rows, so
    after a matrix rebuild they are not read again), else the units."""
    st = I.store()
    if st is not None:
        k = st.get("params", {}).get(name, {}).get(str(s))
        if k is None:
            raise WalkForwardGap(f"{I.pos}: no frozen {name} choice for {s} in {I.wf_file()} (freeze recorded the "
                                 f"seasons it had; a new season needs its tuning run first)")
        return k
    return _choose_units(I, name, s, Ms)


# ----------------------------------------------------------------------------------------------- members
def _prep_cols(cols, P, keep_beta):
    """[[column, fill, mean, sd, coefficient]] for the kept columns."""
    keep = np.where(P.keep)[0]
    return [[str(cols[j]), float(P.fill[j]), float(P.mu[j]), float(P.sd[j]), float(b)] for j, b in zip(keep, keep_beta)]


def _calib(cal):
    if not cal:
        return None
    out = dict(cal)
    if out.get("mode", "step") == "step":
        out["offsets"] = {str(k): float(v) for k, v in (out.get("offsets") or {}).items()}
    if "knots" in out:
        out["knots"] = [[float(x), float(y)] for x, y in out["knots"]]
    return out


# L2's per-column penalty multipliers: one definition, blend_model.L2_PENALTY (the walk-forward tag records them).
L2_PENALTY = BM.L2_PENALTY


def l2_penalty(M, P, lam, pos=None):
    """The LAD-ridge penalty for L2's kept columns: lam, or a vector where L2_PENALTY names a column."""
    mult = L2_PENALTY.get(pos or M.pos) or {}
    if not mult:
        return lam
    v = np.array([float(mult.get(c, 1.0)) for c in M.cols])[P.keep]
    return lam if np.all(v == 1.0) else lam * v


def fit_l2(I, s, w):
    M = I.M
    import variants as VS
    lam = json.loads(choose(I, "L2", s))["lam"]
    tr = M.before(s, w)
    P, Z, _, y, wt = VS.VARIANTS["L2"].prep(M, tr, np.zeros(M.n, bool), s)
    pen = l2_penalty(M, P, lam, I.pos)
    b, beta = E.lad(Z, y, wt, [pen], E.ridge(Z, y, wt, [4.0 * pen]))[0]
    params = {"lam": lam}
    if L2_PENALTY.get(I.pos):
        params["penalty"] = BM.l2_penalty_of(I.pos)
    if BM.starter_w(I.pos):      # the fit's row weights came from the same prep (variants.Lad.row_weights)
        params["starter_w"] = BM.starter_w(I.pos)
    return {"kind": "linear", "b": float(b), "clip": E.CLIP, "cols": _prep_cols(M.cols, P, beta), "calib": None,
            "fit": {"rows": int(tr.sum()), "fit_week": w, "params": params}}


def fit_m1(I, s, w):
    import lightgbm as lgb
    import export as X
    M = I.M
    g = json.loads(choose(I, "M1", s))
    fw = fw_of(w)
    tr = M.before(s, fw)
    wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
    prm = {"objective": "regression_l1", "learning_rate": 0.03, "num_leaves": g["leaves"],
           "min_data_in_leaf": g["min_leaf"], "feature_fraction": 0.5, "max_bin": 63, "verbose": -1,
           "num_threads": 1, "seed": 1}
    keep = m1_columns(I)        # the matrix's columns M1 reads (indices), in matrix order
    Xm = M.X[:, keep] if len(keep) < M.X.shape[1] else M.X
    b = lgb.train(prm, lgb.Dataset(Xm[tr], label=M.y[tr], weight=wt), num_boost_round=g["trees"])
    trees = []
    for ti in b.dump_model()["tree_info"]:
        rows = []
        X.flat_tree(ti["tree_structure"], rows)
        trees.append(rows)
    used = sorted({n[0] for t in trees for n in t if n[0] >= 0})
    remap = {c: i for i, c in enumerate(used)}
    trees = [[[remap[n[0]], float(n[1]), n[2], n[3], n[4]] if n[0] >= 0 else [-1, float(n[1])] for n in t] for t in trees]
    return {"kind": "trees", "init": 0.0, "cols": [M.cols[keep[i]] for i in used], "trees": trees,
            "fit": {"rows": int(tr.sum()), "fit_week": fw, "params": g}}


# The members that read the position's extra inputs (blend_model.INPUT_EXTRA). L2 only (blendfix round,
# reports/blendfix_round.md): with them in M1 too, WR loses on the starters with a weak expected starter (z -3.1);
# in L2 alone they gain at WR (+0.02%, z 2.5) and are level at TE. M1 reads the matrix without them, which is
# exactly the column set and order it was fitted on before (its numbers are unchanged).
EXTRA_MEMBERS = ("L2",)


def m1_columns(I):
    """Indices of the matrix columns M1 reads: all but the position's extra inputs (EXTRA_MEMBERS)."""
    drop = set() if "M1" in EXTRA_MEMBERS else set(BM.INPUT_EXTRA.get(I.pos, ()))
    return [j for j, c in enumerate(I.M.cols) if c not in drop]


def fit_l3(I, s, w):
    from sklearn.linear_model import ElasticNet
    import variants as VS
    M = I.M
    g = json.loads(choose(I, "L3", s))
    fw = fw_of(w)
    tr = M.before(s, fw)
    P, Z, _, y, wt = VS.VARIANTS["L3"].prep(M, tr, np.zeros(M.n, bool), s)
    m = ElasticNet(alpha=g["alpha"], l1_ratio=g["l1_ratio"], max_iter=2000, tol=1e-3).fit(Z, y, sample_weight=wt)
    cal = E.shift_fit(m.predict(Z), y, M.season[tr], s)
    return {"kind": "linear", "b": float(m.intercept_), "clip": E.CLIP, "cols": _prep_cols(M.cols, P, m.coef_),
            "calib": _calib(cal), "fit": {"rows": int(tr.sum()), "fit_week": fw, "params": g}}


def fit_h1(I, s, w):
    """H1 (variants.Mixed, not nested): ridge + per-player intercepts and slopes on vol by backfitting, then the
    champion's median calibration. Exported: the ridge, the two per-player tables, the slope column's scaling."""
    import post as PO  # noqa: F401  (variants imports post)
    import variants as VS
    M = I.M
    fw = fw_of(w)
    tr = M.before(s, fw)
    P, Z, _, y, wt = VS.VARIANTS["L2"].prep(M, tr, np.zeros(M.n, bool), s)
    lam = json.loads(choose(I, "L1", s))["lam"]
    vname = "qb_own" if M.pos == "QB" else "vol"
    vcol = M.ci[vname]
    vmu, vsd = float(P.mu[vcol]), float(P.sd[vcol] or 1.0)
    x = np.nan_to_num((M.X[:, vcol] - P.mu[vcol]) / (P.sd[vcol] or 1.0)).astype(float)
    pid = M.pid[tr]
    eff = np.zeros(tr.sum())
    slope = np.zeros(tr.sum())
    tabs = {}
    for _ in range(3):
        m = E.ridge(Z, y - (eff + slope), wt, [lam])[0]
        e = y - E.lin(m, Z)
        ef, u, inv = VS.shrunk_means(e - slope, wt, pid)
        eff, tabs["pid"] = ef[inv], (u, ef)
        sl, u, inv = VS.shrunk_slopes(e - eff, wt, pid, x[tr])
        slope, tabs["slope"] = sl[inv] * x[tr], (u, sl)
    fit_in = E.lin(m, Z) + eff + slope
    cal = E.shift_fit(fit_in, y, M.season[tr], s)
    return {"kind": "linear", "b": float(m[0]), "clip": E.CLIP, "cols": _prep_cols(M.cols, P, m[1]),
            "calib": _calib(cal),
            "player": {"intercept": {str(k): float(v) for k, v in zip(*tabs["pid"]) if v != 0.0},
                       "slope": {str(k): float(v) for k, v in zip(*tabs["slope"]) if v != 0.0},
                       "slope_col": [vname, vmu, vsd]},
            "fit": {"rows": int(tr.sum()), "fit_week": fw, "params": {"lam": lam}}}


_POOL = {}

# H5's shared column set is pinned (blendfix2 review S4, reports/blendfix2_review.md). H5 reads the columns all three
# matrices share; WR's and TE's extra inputs (blend_model.INPUT_EXTRA, the derived ones included) are left out, so an
# input added to WR/TE (PR 64's qb_good, om_qvol, om_newqb, also in RB's matrix) never enters RB's pooled member,
# whose walk-forward history (RB's tag carries no inputs) was fitted without it. H5_COLS_SHA is the sha256 (first 16
# hex) of that list, in order, as RB's stored history was fitted: a matrix whose shared set differs is refused
# (WalkForwardGap), never silently fitted. To change it: rebuild RB's walk-forward file from scratch on the new set,
# then update the pin.
H5_COLS_SHA = "08d52cfe79d6bca5"             # 1,634 columns (1,628 after the zero-variance drop)


def h5_columns(cols):
    """H5's shared columns from {pos: the matrix's column list}: RB's order, the columns WR and TE also have, minus
    WR's and TE's extra inputs."""
    extra = set(BM.INPUT_EXTRA.get("WR", ())) | set(BM.INPUT_EXTRA.get("TE", ()))
    wr, te = set(cols["WR"]), set(cols["TE"])
    return [c for c in cols["RB"] if c in wr and c in te and c not in extra]


def h5_cols_sha(common):
    return hashlib.sha256("\n".join(common).encode()).hexdigest()[:16]


def check_h5_columns(common, pin=None):
    """Raises WalkForwardGap when H5's shared column set is not the pinned one (H5_COLS_SHA)."""
    pin = H5_COLS_SHA if pin is None else pin
    got = h5_cols_sha(common)
    if got != pin:
        raise WalkForwardGap(f"H5's shared column set changed ({len(common)} columns, sha {got}, pinned {pin}): RB's "
                             f"pooled member would no longer match its walk-forward history. Rebuild RB's "
                             f"walk-forward file on the new set, then update train_blend.H5_COLS_SHA "
                             f"(reports/blendfix2_review.md S4)")


def fit_h5(I, s, w):
    """H5: RB, WR and TE pooled (shared coefficients + a deviation per position), the position's coefficients, then
    the median calibration. Reads all three matrices; the grid point is the one pool_run chose for the season.
    The columns: h5_columns, checked against the pin (check_h5_columns)."""
    import variants as VS
    fw = fw_of(w)
    key = (s, fw)
    if key not in _POOL:
        Ms = {p: (I.M if p == I.pos else D.Mat(p, I.root)) for p in VS.POOL}
        common = h5_columns({p: Ms[p].cols for p in VS.POOL})
        check_h5_columns(common)
        cols = {p: [Ms[p].ci[c] for c in common] for p in VS.POOL}
        g = json.loads(choose(I, "H5", s, Ms))
        tr = {p: Ms[p].before(s, fw) for p in VS.POOL}
        seas = np.concatenate([Ms[p].season[tr[p]] for p in VS.POOL])
        week = np.concatenate([Ms[p].week[tr[p]] for p in VS.POOL])
        w_all = E.norm_w(D.ramp_weights(seas, week, s))
        X_all = np.vstack([Ms[p].X[tr[p]][:, cols[p]] for p in VS.POOL])
        P = E.Prep(X_all, w_all)
        del X_all
        k = P.Z.shape[1]
        G, c, ctr, Zs, ys = {}, {}, {}, {}, {}
        a = 0
        for p in VS.POOL:
            n = int(tr[p].sum())
            Z, wp, y = P.Z[a:a + n], w_all[a:a + n], Ms[p].y[tr[p]]
            a += n
            zm, ym = (wp[:, None] * Z).sum(0) / wp.sum(), float((wp * y).sum() / wp.sum())
            Zc = Z - zm
            G[p], c[p], ctr[p] = Zc.T @ (wp[:, None] * Zc), Zc.T @ (wp * (y - ym)), (zm, ym)
            Zs[p], ys[p] = Z, y
        A = np.zeros((4 * k, 4 * k))
        bvec = np.zeros(4 * k)
        A[:k, :k] = sum(G.values()) + g["lam"] * np.eye(k)
        bvec[:k] = sum(c.values())
        for j, p in enumerate(VS.POOL, 1):
            sl = slice(j * k, (j + 1) * k)
            A[:k, sl] = A[sl, :k] = G[p]
            A[sl, sl] = G[p] + g["lam"] * g["mult"] * np.eye(k)
            bvec[sl] = c[p]
        xs = np.linalg.solve(A, bvec)
        res = {}
        for j, p in enumerate(VS.POOL, 1):
            beta = xs[:k] + xs[j * k:(j + 1) * k]
            m = (ctr[p][1] - float(ctr[p][0] @ beta), beta)
            cal = E.shift_fit(E.lin(m, Zs[p]), ys[p], Ms[p].season[tr[p]], s)
            res[p] = {"kind": "linear", "b": float(m[0]), "clip": E.CLIP, "cols": _prep_cols(common, P, beta),
                      "calib": _calib(cal), "fit": {"rows": int(tr[p].sum()), "fit_week": fw, "params": g,
                                                     "pooled_rows": int(sum(int(t.sum()) for t in tr.values()))}}
        _POOL.clear()
        _POOL[key] = res
    return _POOL[key][I.pos]


def fit_a4(I, s, w, base="L2"):
    """A4 (post.buhlmann on L2's walk-forward residuals): the band constants of the season and each player's
    weighted residual sum and weight before week w (this season 1, last season the carry-over)."""
    import post as PO
    M = I.M
    bl = I.wf(base)
    res = M.y - bl
    band = PO.bands(M)
    ks, carry = PO.buhlmann_params(M, res, band, s)
    k = M.graded & np.isin(M.season, TARGETS) & M.before(s, w) & ~np.isnan(res) & np.isin(M.season, [s - 1, s])
    state = {}
    for i in np.where(k)[0]:
        wt = 1.0 if M.season[i] == s else carry
        if wt == 0.0:
            continue
        sw_sn = state.setdefault(str(M.pid[i]), [0.0, 0.0])
        sw_sn[0] += wt * float(res[i])
        sw_sn[1] += wt
    return {"kind": "credibility", "base": base, "band_col": "om_yrs", "band_fill": 3.0, "band_edges": [1.0, 3.0],
            "k": {str(b): (None if v is None else [float(v[0]), float(v[1])]) for b, v in ks.items()},
            "state": {p: [v[0], v[1]] for p, v in sorted(state.items())},
            "fit": {"rows": int(k.sum()), "fit_week": w, "params": {"carry": float(carry)}}}


def fit_r3m(I, s, w, lam=3.0):
    """R3m: points on the weekly rank alone (ranks/harness.rank_member), rows with a weekly scrape; plus the
    position's extra inputs (blend_model.rank_extra: the matrix's legacy block), recorded as the member's "extra"."""
    import harness as H
    M = I.M
    Rr, cols = I.ranks()
    esh = M.pos == "RB"
    X = H.r3_basis(Rr, cols, M.pos, esh)
    extra = list(BM.rank_extra(M.pos))
    if extra:
        leg = list(M.legacy)
        X = np.column_stack([X] + [M.L[:, leg.index(c)].astype(np.float64) for c in extra])
    has = ~np.isnan(X[:, 0])
    tr = M.before(s, w) & has
    wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
    P = E.Prep(X[tr], wt)
    b, beta = E.lad(P.Z, M.y[tr], wt, [lam], E.ridge(P.Z, M.y[tr], wt, [4.0 * lam]))[0]
    names = ["ecr_wk_l"] + [f"ecr_wk_l>{k:.17g}" for k in H.KNOTS] + ["ecr_wk_na"] + (["om_rb_esh"] if esh else []) + extra
    if not np.all(P.keep):       # the scorer pairs the basis with the kept columns in order
        raise RuntimeError(f"{M.pos} rank member: a zero-variance input ({[n for n, k in zip(names, P.keep) if not k]})")
    out = {"kind": "rank", "b": float(b), "clip": E.CLIP, "knots": [float(k) for k in H.KNOTS], "esh": esh,
           "cols": _prep_cols(names, P, beta), "fit": {"rows": int(tr.sum()), "fit_week": w, "params": {"lam": lam}}}
    if extra:
        out["extra"] = extra
    return out


def fit_champ(I, s, w):
    """The champion (own_model's ridge + median fit, from the store's legacy columns; engines.champ_fs_fit): the
    median coefficients and the ridge (mean) coefficients before the median passes."""
    import own_model as OM
    M = I.M
    V, _ = I.legacy()
    pos = M.pos
    tr = M.before(s, w)
    names = OM.rank_free(pos)     # the store holds no rank column: the rank-free model (own_model.rank_free)
    X = np.column_stack([V[n][tr] for n in names])
    y = M.y[tr]
    wt = D.ramp_weights(M.season[tr], M.week[tr], s)
    n = len(y)
    tw = wt.sum()
    mu = (wt[:, None] * X).sum(0) / tw
    sd = np.sqrt((wt[:, None] * (X - mu) ** 2).sum(0) / tw)
    sd[sd == 0] = 1.0
    Z = np.hstack([np.ones((n, 1)), (X - mu) / sd])
    lam = OM.RIDGE.get(pos, 1.0) * tw / n
    Pm = np.eye(Z.shape[1]) * lam
    Pm[0, 0] = 0.0
    beta = np.linalg.solve(Z.T @ (wt[:, None] * Z) + Pm, Z.T @ (wt * y))
    beta_mean = beta.copy()
    cal = None
    if OM.FIT_MODE.get(pos, "mean_shift") == "median":
        for _ in range(OM.LAD_ITERS):
            a = wt / np.maximum(np.abs(y - Z @ beta), OM.LAD_EPS)
            beta = np.linalg.solve(Z.T @ (a[:, None] * Z) + Pm * (a.sum() / tw), Z.T @ (a * y))
    elif pos in OM.CALIB_POS:
        k = M.season[tr] >= s - 1
        if k.any():
            cal = OM.calib_fit(np.maximum(Z[k] @ beta, 0.0).tolist(), y[k].tolist(), OM.CALIB_MODE)
    return {"kind": "champion", "names": list(names), "mu": [float(x) for x in mu], "sd": [float(x) for x in sd],
            "beta": [float(x) for x in beta], "beta_mean": [float(x) for x in beta_mean], "calib": _calib(cal),
            "qb_layer": pos in OM.QB_LAYER_POS, "fit": {"rows": n, "fit_week": w}}


BLOCK_MEMBERS = ("M1", "L3", "H1", "H5")
_BLOCK = {}
FITTERS = {"L2": fit_l2, "M1": fit_m1, "L3": fit_l3, "H1": fit_h1, "H5": fit_h5, "A4": fit_a4, "R3m": fit_r3m,
           "champ": fit_champ}


def members_of(pos, season):
    if pos == "WR":
        return ["champ", "L2", "M1", "R3m"]
    if pos == "TE":
        return ["champ", "L2", "M1", "R3m"]
    fam = picks(pos, season)
    bad = [n for n in fam if n not in FITTERS]
    if bad:
        raise SystemExit(f"RB {season} picks {bad}: no exporter (supported: {sorted(FITTERS)})")
    out = ["champ", "L2", "M1"] + [n for n in fam if n not in ("L2", "M1")] + ["R3m"]
    return out


# ----------------------------------------------------------------------------------------------- recipe layer
def shift_const(I, series, s, w):
    """The walk-forward median shift for week w: median(y - number) over every earlier graded target-season row
    with a number; 0 until more than SHIFT_MIN rows (champcheck.shift)."""
    M = I.M
    p = I.wf(series)
    k = M.graded & np.isin(M.season, TARGETS) & ~np.isnan(p) & M.before(s, w)
    if k.sum() <= SHIFT_MIN:
        return 0.0, int(k.sum())
    return float(np.median((M.y - p)[k])), int(k.sum())


def shift_table(I, series, s, w):
    """The level table of the median shift for week w (blend_model.level_shift_table) over the rows shift_const
    reads; [] under SHIFT_MIN rows or when the bands don't qualify (the constant then serves)."""
    M = I.M
    p = I.wf(series)
    k = M.graded & np.isin(M.season, TARGETS) & ~np.isnan(p) & M.before(s, w)
    if k.sum() <= SHIFT_MIN:
        return []
    return BM.level_shift_table(p[k].tolist(), M.y[k].tolist())


HI_LINE_ALT = {"RB": "E3", "TE": "E6"}     # this week's rank-free series (recipes' "unranked")


def _wmedian(x, wt):
    o = np.argsort(x, kind="stable")
    c = np.cumsum(wt[o])
    return float(x[o][np.searchsorted(c, 0.5 * c[-1])])


def hi_line_g(I, s, w):
    """The high-line lift for week w (blend_model.HI_LINE_POS; reports/research_starters_over.md, rb_hi_line):
    {"g", "rows_hi", "rows_other", "implied"}. Over every earlier graded target-season row, the served number is
    rebuilt walk-forward as this week's recipe made it (the ranked series where a fresh rank is served, else the
    rank-free one; each week's own median shift from the rows before it; the line lean toward the champion, QB-change
    lean included where its columns are there) and g = the served-weighted median of scored/served - 1 on rows of a
    team implied for HI_LINE_IMPLIED+ minus the same on the other rows (rows served 1+ only), clipped to
    +-HI_LINE_CLIP; 0 under HI_LINE_MIN_ROWS rows on either side."""
    M = I.M
    out = {"g": 0.0, "rows_hi": 0, "rows_other": 0, "implied": BM.HI_LINE_IMPLIED}
    if BM.LEAN_COL not in M.ci:
        return out
    r3, alt, champ = I.wf("R3"), I.wf(HI_LINE_ALT[I.pos]), I.wf("champ")
    u = np.where(I.fresh() & ~np.isnan(r3), r3, alt)
    imp = M.X[:, M.ci[BM.LEAN_COL]].astype(float)
    k = M.graded & np.isin(M.season, TARGETS) & M.before(s, w) & ~np.isnan(u)
    if not k.any():
        return out
    order = M.season * 100 + M.week
    shift = np.zeros(M.n)
    for o in np.unique(order[k]):
        past = k & (order < o)
        if past.sum() > SHIFT_MIN:
            shift[(order == o) & k] = float(np.median((M.y - u)[past]))
    qcols = [c for c in BM.QB_LEAN_COLS if c in M.ci]
    idx = np.where(k)[0]
    lw = np.zeros(M.n)
    for i in idx:
        row = {c: float(M.X[i, M.ci[c]]) for c in qcols} if len(qcols) == len(BM.QB_LEAN_COLS) else None
        lw[i] = BM.lean_weight_for(None if np.isnan(imp[i]) else float(imp[i]), I.pos, row, ret=False)
    raw = np.maximum(u + shift, 0.0)
    served = np.where(np.isnan(champ), raw, np.maximum((1 - lw) * raw + lw * np.nan_to_num(champ), 0.0))
    ok = k & (served >= 1.0) & ~np.isnan(imp)
    ev = imp >= BM.HI_LINE_IMPLIED
    pe, po = ok & ev, ok & ~ev
    out["rows_hi"], out["rows_other"] = int(pe.sum()), int(po.sum())
    if pe.sum() < BM.HI_LINE_MIN_ROWS or po.sum() < BM.HI_LINE_MIN_ROWS:
        return out
    ratio = M.y / np.maximum(served, 1.0) - 1.0
    g = _wmedian(ratio[pe], served[pe]) - _wmedian(ratio[po], served[po])
    out["g"] = round(float(np.clip(g, -BM.HI_LINE_CLIP, BM.HI_LINE_CLIP)), 6)
    return out


def mate_out_g(I, s, w):
    """The back-out lift for week w (blend_model.MATE_OUT_POS, off; reports/research_rb_mate_out.md, rb_back_out):
    {"g", "rows_event", "rows_other", "csh"}. The served number is rebuilt walk-forward over every earlier graded
    target-season row as hi_line_g rebuilds it (the ranked series where a fresh rank is served, each week's own
    median shift, the line and QB-change lean; before the high-line lift and triggered recency); g = the served-weighted median of scored/served - 1 on rows with a MATE_OUT_CSH+ carry back out minus the
    same on the other rows (rows served 1+ only), clipped to +-MATE_OUT_CLIP; 0 under MATE_OUT_MIN_ROWS rows on
    either side or without the column."""
    M = I.M
    out = {"g": 0.0, "rows_event": 0, "rows_other": 0, "csh": BM.MATE_OUT_CSH}
    if BM.LEAN_COL not in M.ci or BM.MATE_OUT_COL not in M.ci or I.pos not in HI_LINE_ALT:
        return out
    r3, alt, champ = I.wf("R3"), I.wf(HI_LINE_ALT[I.pos]), I.wf("champ")
    u = np.where(I.fresh() & ~np.isnan(r3), r3, alt)
    imp = M.X[:, M.ci[BM.LEAN_COL]].astype(float)
    k = M.graded & np.isin(M.season, TARGETS) & M.before(s, w) & ~np.isnan(u)
    if not k.any():
        return out
    order = M.season * 100 + M.week
    shift = np.zeros(M.n)
    for o in np.unique(order[k]):
        past = k & (order < o)
        if past.sum() > SHIFT_MIN:
            shift[(order == o) & k] = float(np.median((M.y - u)[past]))
    qcols = [c for c in BM.QB_LEAN_COLS if c in M.ci]
    lw = np.zeros(M.n)
    for i in np.where(k)[0]:
        row = {c: float(M.X[i, M.ci[c]]) for c in qcols} if len(qcols) == len(BM.QB_LEAN_COLS) else None
        lw[i] = BM.lean_weight_for(None if np.isnan(imp[i]) else float(imp[i]), I.pos, row, ret=False)
    raw = np.maximum(u + shift, 0.0)
    served = np.where(np.isnan(champ), raw, np.maximum((1 - lw) * raw + lw * np.nan_to_num(champ), 0.0))
    csh = M.X[:, M.ci[BM.MATE_OUT_COL]].astype(float)
    ok = k & (served >= 1.0)
    ev = np.nan_to_num(csh) >= BM.MATE_OUT_CSH
    pe, po = ok & ev, ok & ~ev
    out["rows_event"], out["rows_other"] = int(pe.sum()), int(po.sum())
    if pe.sum() < BM.MATE_OUT_MIN_ROWS or po.sum() < BM.MATE_OUT_MIN_ROWS:
        return out
    ratio = M.y / np.maximum(served, 1.0) - 1.0
    g = _wmedian(ratio[pe], served[pe]) - _wmedian(ratio[po], served[po])
    out["g"] = round(float(np.clip(g, -BM.MATE_OUT_CLIP, BM.MATE_OUT_CLIP)), 6)
    return out


def rank_weight(I, s, w):
    """The rank member's weight for week w at a RANK_WEIGHT position: {"a", "b", "from_season", "w", "rows", "form"}.
    (a, b) minimise the ramp-weighted absolute error of the mixed number, with the median shift it would have had,
    over every earlier graded target-season row (a row without a fresh rank counts at its rank-free number): a on
    its grid, then b given a, then a again given b; b stays 0 until a row of `from_season` on is graded. w is the
    weight for the export's own season. Under SHIFT_MIN rows: 0 (the rank-free number)."""
    cfg = RANK_WEIGHT[I.pos]
    M = I.M
    blend, rm = I.wf("E4"), I.wf("R3m")
    out = {"a": 0.0, "b": 0.0, "from_season": int(cfg["from_season"]), "form": cfg["form"], "w": 0.0}
    tr = M.graded & np.isin(M.season, TARGETS) & M.before(s, w) & ~np.isnan(blend)
    out["rows"] = int(tr.sum())
    if cfg["form"] == "fixed":
        out["a"] = out["w"] = float(cfg["fixed"])
        return out
    if tr.sum() < SHIFT_MIN:
        return out
    has = (~np.isnan(rm) & I.fresh())[tr]
    late = (M.season[tr] >= cfg["from_season"]) & has
    rw = D.ramp_weights(M.season[tr], M.week[tr], s)
    y, bb, rr = M.y[tr], blend[tr], np.nan_to_num(rm[tr])
    top = float(cfg["max"])
    grid = np.round(np.arange(0.0, top + 1e-9, cfg["step"]), 3)

    def loss(wv):
        p = np.where(has, (1 - wv) * bb + wv * rr, bb)
        c = np.median(y - p)
        return float((rw * np.abs(y - np.maximum(p + c, 0.0))).sum())
    a = min(grid, key=lambda v: loss(np.full(len(y), v)))
    b = 0.0
    if late.any():
        bgrid = np.round(np.arange(-top, top + 1e-9, cfg["step"]), 3)
        b = min(bgrid, key=lambda v: loss(np.where(late, np.clip(a + v, 0, top), a)))
        a = min(grid, key=lambda v: loss(np.where(late, np.clip(v + b, 0, top), v)))
    out["a"], out["b"] = float(a), float(b)
    out["w"] = float(np.clip(a + b, 0, top)) if s >= cfg["from_season"] else float(a)
    return out


def stack_weights(I, mem, s, w, r3=False):
    """post.stack's weights for week w: per context split and side, the LAD simplex weights on the last 6,000
    earlier graded target-season rows ([champion] + members; equal weights under 300 rows on a side)."""
    import post as PO
    M = I.M
    k = M.graded & np.isin(M.season, TARGETS) & M.before(s, w)
    past = PO.order(M, k)[-STACK_ROWS:]
    cols = [I.wf("champ")] + [I.wf(n) for n in mem]
    if r3:
        cols.append(I.r3_filled(mem))
    A = np.column_stack([c[past] for c in cols])
    out = []
    for sp in SPLITS:
        side = I.split(sp)[past]
        ws = []
        for val in (True, False):
            kp = side == val
            if kp.sum() >= STACK_MIN:
                ws.append([float(x) for x in PO.lad_simplex(A[kp], M.y[past[kp]])])
            else:
                ws.append([1.0 / A.shape[1]] * A.shape[1])
        out.append(ws)
    return out


def recipes(I, s, w):
    pos = I.pos
    if pos == "WR":
        c, n = shift_const(I, "E4", s, w)
        r = {"kind": "mean", "members": ["L2", "M1"], "shift": c, "shift_rows": n, "series": "E4"}
        wt = rank_weight(I, s, w)
        cr, nr = shift_const(I, "R3", s, w)
        v = wt["w"]
        ranked = {"kind": "weighted", "members": ["L2", "M1", "R3m"], "weights": [(1.0 - v) / 2, (1.0 - v) / 2, v],
                  "rank_weight": wt, "shift": cr, "shift_rows": nr, "series": "R3"}
        if pos not in BM.LEVEL_SHIFT_POS:       # off: the export is exactly today's
            return {"this_week": {"ranked": ranked, "unranked": r}, "later": r}
        # on (reports/research_mcconkey_gap.md): this week's recipes carry their own series' level table; later
        # weeks keep the constant (the table was tested on this week's number only)
        ranked["shift_table"] = shift_table(I, "R3", s, w)
        return {"this_week": {"ranked": ranked, "unranked": dict(r, shift_table=shift_table(I, "E4", s, w))},
                "later": r}
    c6, n6 = shift_const(I, "E6", s, w)
    e6 = {"kind": "mean", "members": ["champ", "L2", "M1"], "shift": c6, "shift_rows": n6, "series": "E6"}
    cr, nr = shift_const(I, "R3", s, w)
    if pos == "TE":
        ranked = {"kind": "mean", "members": ["champ", "L2", "M1", "R3m"], "shift": cr, "shift_rows": nr, "series": "R3"}
        return {"this_week": {"ranked": ranked, "unranked": e6}, "later": e6}
    fam = picks(pos, s)
    c3, n3 = shift_const(I, "E3", s, w)
    unranked = {"kind": "stack", "members": ["champ"] + fam, "splits": list(SPLITS),
                "weights": stack_weights(I, fam, s, w), "shift": c3, "shift_rows": n3, "series": "E3"}
    ranked = {"kind": "stack", "members": ["champ"] + fam + ["R3m"], "splits": list(SPLITS),
              "weights": stack_weights(I, fam, s, w, r3=True), "shift": cr, "shift_rows": nr, "series": "R3"}
    return {"this_week": {"ranked": ranked, "unranked": unranked}, "later": e6}


# ----------------------------------------------------------------------------------------------- versions
def store_manifest_hash():
    f = ROOT / ".cache" / "fstore" / "manifest.json"
    return hashlib.sha256(f.read_bytes()).hexdigest()[:16] if f.exists() else None


_REG = {}


def registry_hash():
    if "h" not in _REG:
        try:
            import fs_live
            _REG["h"] = fs_live.registry_hash()
        except Exception as e:  # noqa: BLE001
            _REG["h"] = f"unavailable: {type(e).__name__}"
    return _REG["h"]


def bakeoff_registry_hash():
    f = ROOT / "reports" / "registry" / "foundation_bakeoff_20261205.json"
    g = BAKE / "ranks" / "registry.json"
    return hashlib.sha256(f.read_bytes() + g.read_bytes()).hexdigest()[:16]


# ----------------------------------------------------------------------------------------------- export
# ----------------------------------------------------------------------------------------------- drift guards
GUARD_WEEKS = 8          # the input profile: the last 8 weeks with rows before the export's week
GUARD_SD = 4.0           # the output band: the walk-forward weekly statistic's mean +- 4 SD


def _r(x, k=6):
    return None if x is None or not np.isfinite(x) else float(f"{float(x):.{k}g}")


def input_profile(I, s, w, cols, weeks=GUARD_WEEKS):
    """{"weeks": [[s, w]...], "fields": [...], "cols": {col: [mean of weekly means, SD of weekly means, 0.5% and
    99.5% quantiles of the rows, null share]}} over the last `weeks` (season, week)s with matrix rows before (s, w):
    what a live build's rows of one week are compared with (blend_live.input_guard). The quantiles carry the
    guard; the weekly mean and SD are for the build log (a mean rule trips on 16-23 columns of every history week:
    rare events, trends and ratio columns with heavy tails; reports/foundation_wirein.md)."""
    M = I.M
    keep = guard_weeks(M, s, w, weeks)
    ci = {c: j for j, c in enumerate(M.cols)}
    masks = [(M.season == a) & (M.week == b) for a, b in keep]
    allm = np.any(masks, axis=0) if masks else np.zeros(M.n, bool)
    out = {}
    for c in sorted(cols):
        j = ci.get(c)
        if j is None:
            continue
        x = M.X[:, j].astype(float)
        means = []
        for m in masks:
            v = x[m]
            v = v[~np.isnan(v)]
            if len(v):
                means.append(v.mean())
        v = x[allm]
        null = float(np.isnan(v).mean()) if len(v) else None
        v = v[~np.isnan(v)]
        lo, hi = (np.quantile(v, [0.005, 0.995]) if len(v) else (None, None))
        out[c] = [_r(np.mean(means), 4) if means else None, _r(np.std(means, ddof=1), 3) if len(means) > 1 else None,
                  _r(lo, 4) if lo is not None else None, _r(hi, 4) if hi is not None else None,
                  _r(null, 3) if null is not None else None]
    return {"weeks": [list(k) for k in keep], "fields": ["mean", "sd_weekly", "q005", "q995", "null"], "cols": out}


def output_band(I, s, w, sd=GUARD_SD):
    """{recipe: {"mean_diff": [lo, hi], "mad": [lo, hi], "weeks", "centre"}}: each week's mean of (recipe - champion)
    and mean |recipe - champion| over the position's rows, walk-forward (target seasons, weeks before (s, w)), and
    the band mean +- `sd` SD that a live build's week must sit in (blend_live.output_guard)."""
    M = I.M
    st = stored_numbers(I)
    ch = I.wf("champ")
    out = {}
    for rec, p in (("this_week", st["ship"]), ("later", st.get("later", st["ship"]))):
        ok = ~np.isnan(p) & ~np.isnan(ch) & np.isin(M.season, TARGETS)
        ok &= (M.season < s) | ((M.season == s) & (M.week < w))
        md, mad = [], []
        for a, b in sorted({(int(x), int(y)) for x, y in zip(M.season[ok], M.week[ok])}):
            k = ok & (M.season == a) & (M.week == b)
            if k.sum() < 20:
                continue
            d = p[k] - ch[k]
            md.append(d.mean())
            mad.append(np.abs(d).mean())
        if len(md) < 4:
            continue
        band = {}
        for name, v in (("mean_diff", md), ("mad", mad)):
            mu, sg = float(np.mean(v)), float(np.std(v, ddof=1))
            band[name] = [_r(mu - sd * sg), _r(mu + sd * sg)]
            band[name + "_range"] = [_r(min(v)), _r(max(v))]
        band["centre"] = [_r(np.mean(md)), _r(np.mean(mad))]
        band["weeks"] = len(md)
        out[rec] = band
    return out


INFLUENCE_FACTORS = (10.0, 0.01)   # the units changes the scan applies to one column at a time (x10, /100)
INFLUENCE_TOP = 15                 # columns kept per recipe, by influence
INFLUENCE_MIN = 0.02               # ... with at least this mean absolute change in the recipe's median (points)


def guard_weeks(M, s, w, weeks=GUARD_WEEKS):
    """The last `weeks` (season, week)s with matrix rows before (s, w): the input profile's weeks."""
    have = sorted({(int(a), int(b)) for a, b in zip(M.season, M.week) if (int(a), int(b)) < (int(s), int(w))})
    return have[-weeks:]


def col_values(I, c):
    """One column over every matrix row, as the live rows carry it: the rank columns from the ranks file, the
    store's (and legacy) columns from the matrix (what input_profile reads). None if the matrix lacks it."""
    M = I.M
    if c in BM.RANK_COLS[I.pos]:
        Rr, rcols = I.ranks()
        if c in rcols:
            v = Rr[:, rcols.index(c)].astype(float)
            # a gate-closed row carries no rank, as the live rows (blend_model.add_ranks) and hist_rows
            return np.where(I.fresh(), v, np.nan) if I.pos in RANK_WEIGHT else v
    j = M.ci.get(c)
    if j is None and c in BM.rank_extra(I.pos) and c in list(M.legacy):
        # the rank member's extra input (blend_model.RANK_RET_POS): a champion field the store's columns lack, read
        # where fit_r3m reads it (the matrix's legacy block), so the column guard can profile it
        return M.L[:, list(M.legacy).index(c)].astype(float)
    return None if j is None else M.X[:, j].astype(float)


def rank_member_extra(members):
    """The extra inputs the export's rank members read (each member's own "extra"), in order, no repeats."""
    out = []
    for m in (members or {}).values():
        if isinstance(m, dict) and m.get("kind") == "rank":
            out += [c for c in m.get("extra") or () if c not in out]
    return out


RANK_KNOWN = "ecr_wk_na"     # a rank column's null share is read on the rows with a usable scrape (this one set)
COLUMN_FIELDS = ["mean", "sd_weekly", "q005", "q995", "mean_abs", "sd_within", "null"]


def _week_stats(v, known=None):
    """(mean, mean |x|, within-week SD, share null) of one week's values, or None with no value. The share null is
    among the rows where `known` is true (a rank column: the rows with a usable scrape), None when there are none."""
    k = np.ones(len(v), bool) if known is None else known
    nk = int(k.sum())
    null = float(np.isnan(v[k]).mean()) if nk else None
    v = v[~np.isnan(v)]
    if not len(v):
        return None
    return float(v.mean()), float(np.abs(v).mean()), float(v.std()), null


def column_profile(I, keep, cols):
    """{col: [mean of weekly means, SD of weekly means, 0.5% and 99.5% quantiles, mean of weekly mean |x|, mean of
    weekly within-week SDs, mean weekly null share]} over the weeks `keep`: what blend_live.column_guard compares
    each influential column's live week with (COLUMN_FIELDS). A rank column's null share is among the rows with a
    usable scrape (RANK_KNOWN not null): a row without one takes the rank-free recipe by design."""
    M = I.M
    masks = [(M.season == a) & (M.week == b) for a, b in keep]
    allm = np.any(masks, axis=0) if masks else np.zeros(M.n, bool)
    known = None
    if BM.RANK_COLS.get(I.pos):
        kv = col_values(I, RANK_KNOWN)
        known = None if kv is None else ~np.isnan(kv)
    out = {}
    for c in cols:
        x = col_values(I, c)
        if x is None:
            continue
        kn = known if c in BM.RANK_COLS[I.pos] else None
        st = [t for t in (_week_stats(x[m], None if kn is None else kn[m]) for m in masks) if t is not None]
        v = x[allm]
        v = v[~np.isnan(v)]
        if len(st) < 2 or not len(v):
            continue
        lo, hi = np.quantile(v, [0.005, 0.995])
        means = [t[0] for t in st]
        nulls = [t[3] for t in st if t[3] is not None]
        out[c] = [_r(np.mean(means), 4), _r(np.std(means, ddof=1), 3), _r(lo, 4), _r(hi, 4),
                  _r(np.mean([t[1] for t in st]), 4), _r(np.mean([t[2] for t in st]), 4),
                  _r(np.mean(nulls), 3) if nulls else None]
    return out


def influence(I, s, w, exp, keep=None, factors=INFLUENCE_FACTORS):
    """{recipe: {col: mean |change in the recipe's median|}} over the guard weeks' rows when one input column at a
    time is multiplied by each of `factors` (the larger of the two). The champion is held at its unchanged number:
    live, it is own_model's own number, which the blend's rows do not feed. Exact (the scorer's own member
    functions), but only the members that read the column are re-scored."""
    M = I.M
    keep = keep if keep is not None else guard_weeks(M, s, w)
    idx = np.where(np.any([(M.season == a) & (M.week == b) for a, b in keep], axis=0))[0] if keep else []
    rows = hist_rows(I, idx)
    model = BM.load(exp, build=None)
    mems = model.members
    sc = model.store_cols
    state, _, _ = model.state_check(rows)
    pids = [str(r.get("pid")) if state else None for r in rows]
    X = [dict(zip(sc, BM._f32([BM._num(r.get(c)) for c in sc]))) for r in rows]
    base = [model.member_numbers(r, None, state) for r in rows]
    n = len(rows)
    if not n:
        return {rec: {} for rec in BM.RECIPES}
    med0 = {rec: [model.from_members(m, cm, r, rec)[rec]["median"] for (m, cm), r in zip(base, rows)]
            for rec in BM.RECIPES}
    # linear members: each column's term per row (the scorer's sum, term by term) and the uncalibrated total
    lin = {}
    for name, m in mems.items():
        if m["kind"] != "linear":
            continue
        terms = {}
        tot = np.full(n, float(m["b"]))
        clip = m["clip"]
        for c, fill, mu, sd, beta in m["cols"]:
            xv = np.array([fill if x.get(c) is None else x[c] for x in X], float)
            t = beta * np.clip((xv - mu) / sd, -clip, clip)
            terms[c] = (t, fill, mu, sd, beta)
            tot = tot + t
        pl = m.get("player")
        if pl:
            c, mu, sd = pl["slope_col"]
            xs = np.array([0.0 if x.get(c) is None else (x[c] - mu) / sd for x in X])
            tot = tot + np.array([pl["intercept"].get(p, 0.0) + pl["slope"].get(p, 0.0) * z for p, z in zip(pids, xs)])
        lin[name] = (tot, terms)
    # tree members: each tree's leaf per row, and which trees split on each column
    trees = {}
    for name, m in mems.items():
        if m["kind"] != "trees":
            continue
        cols = m["cols"]
        xs_all = [[x.get(c) for c in cols] for x in X]
        uses, leaf = {}, []
        for ti, t in enumerate(m["trees"]):
            for node in t:
                if node[0] >= 0:
                    uses.setdefault(cols[node[0]], set()).add(ti)
            leaf.append([_leaf(t, xs) for xs in xs_all])
        tot = [m["init"] + sum(leaf[ti][i] for ti in range(len(leaf))) for i in range(n)]
        trees[name] = (cols, xs_all, {c: sorted(v) for c, v in uses.items()}, leaf, tot)
    rank_cols = {"ecr_wk_l", "ecr_wk_na", "om_rb_esh"} | set(rank_member_extra(mems))
    split_cols = {"om_lead", "om_g"}
    cand = sorted(set(exp.get("columns") or []) | set(sc) | set(rank_member_extra(mems))   # the split columns are in the export's list
                  | (set(BM.RANK_COLS[I.pos]) if any(m["kind"] == "rank" for m in mems.values()) else set()))
    out = {rec: {} for rec in BM.RECIPES}
    for c in cand:
        best = {rec: 0.0 for rec in BM.RECIPES}
        for f in factors:
            new = [dict(m) for m, _ in base]
            touched = set()
            for name, (tot, terms) in lin.items():
                m = mems[name]
                d = np.zeros(n)
                if c in terms:
                    t, fill, mu, sd, beta = terms[c]
                    xv = np.array([fill if x.get(c) is None else float(np.float32(x[c] * f)) for x in X])
                    d = beta * np.clip((xv - mu) / sd, -m["clip"], m["clip"]) - t
                pl = m.get("player")
                if pl and pl["slope_col"][0] == c:
                    _, mu, sd = pl["slope_col"]
                    for i, x in enumerate(X):
                        if x.get(c) is not None:
                            d[i] += pl["slope"].get(pids[i], 0.0) * (float(np.float32(x[c] * f)) - x[c]) / sd
                for i in np.nonzero(d)[0]:
                    new[i][name] = BM._calibrated(m.get("calib"), float(tot[i] + d[i]))
                    touched.add(int(i))
            for name, (cols, xs_all, uses, leaf, tot) in trees.items():
                if c not in uses:
                    continue
                j = cols.index(c)
                for i, xs in enumerate(xs_all):
                    if xs[j] is None:
                        continue
                    xs2 = list(xs)
                    xs2[j] = float(np.float32(xs[j] * f))
                    d = sum(_leaf(mems[name]["trees"][ti], xs2) - leaf[ti][i] for ti in uses[c])
                    if d:
                        v = tot[i] + d
                        new[i][name] = v if v > 0.0 else 0.0
                        touched.add(i)
            rows2 = None
            if c in rank_cols or c in split_cols:
                rows2 = [dict(r, **{c: (r[c] * f if BM._num(r.get(c)) is not None else r.get(c))}) for r in rows]
                touched |= set(range(n))
            for name, m in mems.items():
                if m["kind"] == "rank" and c in rank_cols:
                    for i in range(n):
                        new[i][name] = BM.score_rank(m, rows2[i])
            for name, m in mems.items():
                if m["kind"] != "credibility":
                    continue
                for i in list(touched) if m["band_col"] != c else range(n):
                    x = X[i] if m["band_col"] != c or X[i].get(c) is None else dict(X[i], **{c: float(np.float32(X[i][c] * f))})
                    new[i][name] = BM.score_credibility(m, x, pids[i], new[i].get(m["base"]))
                    touched.add(i)
            for rec in BM.RECIPES:
                tot_d = 0.0
                for i in touched:
                    a = med0[rec][i]
                    if a is None:
                        continue
                    b = model.from_members(new[i], base[i][1], rows2[i] if rows2 else rows[i], rec)[rec]["median"]
                    tot_d += abs((b if b is not None else 0.0) - a)
                best[rec] = max(best[rec], tot_d / n)
        for rec in BM.RECIPES:
            if best[rec] > 0:
                out[rec][c] = best[rec]
    return out


def _leaf(t, xs):
    """One tree's leaf value for a row's values (blend_model.score_trees, one tree)."""
    nd = t[0]
    while nd[0] >= 0:
        xv = xs[nd[0]]
        left = (nd[2] if nd[2] is not None else 0.0 <= nd[1]) if xv is None else xv <= nd[1]
        nd = t[nd[3] if left else nd[4]]
    return nd[1]


def influential(I, s, w, exp, top=INFLUENCE_TOP, floor=INFLUENCE_MIN):
    """The per-column guard's part of the export: {"weeks", "factors", "top": {recipe: [[col, influence]...]},
    "cols": {col: column_profile's stats}} for the `top` most influential columns of each recipe (at least `floor`
    points of mean absolute change), plus the position's extra inputs (blend_model.INPUT_EXTRA) at that floor."""
    keep = guard_weeks(I.M, s, w)
    inf = influence(I, s, w, exp, keep)
    tops = {}
    # the rank member's extra inputs (om_ret at a RANK_RET_POS position): listed wherever influential, and always
    # profiled, so a live week without the column (no league scoring: every row at the fill) trips the null share
    rx = rank_member_extra((exp or {}).get("members"))
    extra = set(BM.INPUT_EXTRA.get(I.pos, ())) | set(rx)
    for rec, d in inf.items():
        ranked = sorted(((v, c) for c, v in d.items() if v >= floor), key=lambda t: (-t[0], t[1]))
        # the top columns, plus the position's extra inputs wherever influential (blendfix round)
        ranked = ranked[:top] + [(v, c) for v, c in ranked[top:] if c in extra]
        tops[rec] = [[c, _r(v, 3)] for v, c in ranked]
    cols = sorted({c for v in tops.values() for c, _ in v} | set(rx))
    return {"weeks": [list(k) for k in keep], "factors": list(INFLUENCE_FACTORS),
            "fields": COLUMN_FIELDS, "top": tops,
            "cols": column_profile(I, keep, cols)}


EVENT_FIELDS = ["share", "min_week_share", "weeks"]


def event_profile(I, keep):
    """{col: [share of event rows, lowest weekly share, weeks]} for the position's event inputs
    (blend_model.event_inputs) over the weeks `keep`: an event row is a finite, non-zero value, read on the rows where
    the flag's base field (blend_model.EVENT_BASE) is 1, if any. What blend_live.event_guard compares a live week's
    share with. A column the matrix lacks, or with no finite value, is left out; so is one whose base field the
    matrix lacks (logged): live reads no row then, so no entry ("no profile entry") is what agrees with it."""
    M = I.M
    out = {}
    for c in BM.event_inputs(I.pos):
        x = col_values(I, c)
        if x is None:
            continue
        base = np.ones(len(x), bool)
        bf = BM.EVENT_BASE.get(BM.DERIVED_X[I.pos][c][0])
        if bf is not None:
            b = col_values(I, bf)
            if b is None:
                log(f"event_profile {I.pos} {c}: the matrix has no {bf} (its base): left out")
                continue
            base = b == 1
        ok = base & ~np.isnan(x)
        weekly = []
        tot_n, tot_e = 0, 0
        for a, b in keep:
            k = ok & (M.season == a) & (M.week == b)
            n = int(k.sum())
            if n:
                e = int((x[k] != 0).sum())
                weekly.append(e / n)
                tot_n += n
                tot_e += e
        if not tot_n:
            continue
        out[c] = [_r(tot_e / tot_n, 4), _r(min(weekly), 4), len(weekly)]
    return out


def guards(I, s, w, cols, exp=None):
    out = {"inputs": input_profile(I, s, w, cols), "output": output_band(I, s, w)}
    out["inputs"]["events"] = event_profile(I, guard_weeks(I.M, s, w))
    out["inputs"]["event_fields"] = EVENT_FIELDS
    if exp is not None:
        out["columns"] = influential(I, s, w, exp)
    return out


def add_guards(s, w, positions=("RB", "WR", "TE"), out=MODELS, root=None):
    """Add the drift guards to the exports already in `out` (no refit: members and recipes keep their bytes).
    Refused (WalkForwardGap, nothing written) under fit's completeness rule (check_coverage): a matrix with no
    graded rows for the week before w, or walk-forward series with a gap, would profile the wrong weeks."""
    res = {}
    for pos in positions:
        path = BM.model_path(pos, out)
        exp = BM._read(path)
        if (exp.get("season"), exp.get("week")) != (int(s), int(w)):
            raise ValueError(f"{path} is as of {exp.get('season')} week {exp.get('week')}, not {s} week {w}")
        I = Inputs(pos, root)
        check_coverage(I, s, w)
        exp["guards"] = guards(I, s, w, exp["columns"], exp)
        write(exp, path)
        res[pos] = {"cols": len(exp["guards"]["inputs"]["cols"]), "output": exp["guards"]["output"]}
    return res


def fit(pos, s, w, root=None, I=None):
    """The export as of (s, w): every member and the recipes fitted on graded rows before week w."""
    I = I or Inputs(pos, root)
    check_coverage(I, s, w)
    check_inputs(I)
    t0 = time.time()
    mem = {}
    timings = {}
    for n in members_of(pos, s):
        t = time.time()
        if n in BLOCK_MEMBERS:          # refitted at the 4-week block's first week: one fit serves the block
            key = (pos, n, s, fw_of(w))
            if key not in _BLOCK:
                _BLOCK[key] = FITTERS[n](I, s, w)
            mem[n] = _BLOCK[key]
        else:
            mem[n] = FITTERS[n](I, s, w)
        timings[n] = round(time.time() - t, 2)
    t = time.time()
    rec = recipes(I, s, w)
    timings["recipes"] = round(time.time() - t, 2)
    cols = set()
    for m in mem.values():
        if m["kind"] in ("linear", "trees"):
            cols |= {c[0] if isinstance(c, list) else c for c in m["cols"]}
        elif m["kind"] == "champion":
            cols |= set(m["names"])
        elif m["kind"] == "credibility":
            cols.add(m["band_col"])
        if m.get("player"):
            cols.add(m["player"]["slope_col"][0])
    for r in (rec["this_week"], rec["later"]):
        for spec in (r.values() if "kind" not in r else [r]):
            if spec["kind"] == "stack":
                cols |= {"om_lead", "om_g"}
    import own_model as OM
    exp = {"format": FORMAT, "pos": pos, "season": int(s), "week": int(w),
           "as_of": f"fitted on graded rows before {s} week {w}",
           "columns": sorted(cols), "rank_columns": BM.RANK_COLS[pos] if "R3m" in mem else [],
           "registry_hash": registry_hash(), "store_manifest": store_manifest_hash(),
           "bakeoff_registry": bakeoff_registry_hash(),
           "champion_version": BM.champion_version(pos, OM), "members": mem, "recipes": rec,
           "mean_rule": "max(unshifted number + champion mean - champion median, 0)"}
    if pos in BM.HI_LINE_POS:           # off: the export is exactly today's
        exp["hi_line"] = hi_line_g(I, s, w)
    if pos in BM.MATE_OUT_POS:          # off: the export is exactly today's
        exp["mate_out"] = mate_out_g(I, s, w)
    t = time.time()
    exp["guards"] = guards(I, s, w, exp["columns"], exp)
    timings["guards"] = round(time.time() - t, 2)
    log(pos, s, w, "fitted", f"{time.time() - t0:.1f}s", json.dumps(timings))
    return exp, timings


def dump(exp):
    """Deterministic bytes: sorted keys, compact, gzip with no timestamp."""
    return gzip.compress(json.dumps(exp, sort_keys=True, separators=(",", ":")).encode(), mtime=0)


def write(exp, path):
    """A .json.gz path: one gzip file (work files in .cache/blend/exports); otherwise a folder (blend_model.save:
    one uncompressed file per member, what data/models holds so git can delta it)."""
    path = Path(path)
    if not path.name.endswith(".gz"):
        return BM.save(exp, path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(dump(exp))
    tmp.rename(path)
    return path


def export_path(pos, s, w, out=None):
    return Path(out or WORK / "exports") / f"blend_{pos}_{s}_{w}.json.gz"


# ----------------------------------------------------------------------------------------------- history rows
def hist_rows(I, idx):
    """Matrix rows as the scorer's dicts: store columns (float32 values), legacy columns at full precision, the rank
    columns, ids."""
    M = I.M
    lost = [c for c in BM.FLAG_ONLY.get(I.pos, ()) if c not in getattr(M, "flag_names", ())]
    if lost:        # else the derived inputs would read the training fill on every row, silently
        raise WalkForwardGap(f"{I.pos}: the matrix holds no flag-only column {lost} (blend_model.FLAG_ONLY): rebuild "
                             f"the matrices (train_weekly.py _step matrices) on today's code")
    want = list(BM.RANK_COLS[I.pos])
    Rr, rcols = I.ranks() if want else (None, [])
    rj = [rcols.index(c) for c in want]
    li = {c: j for j, c in enumerate(M.legacy)}
    use = I.served_rank() if want else None      # a gate-closed row carries no rank, as blend_model.add_ranks leaves it
    out = []
    for i in idx:
        d = {c: (None if np.isnan(v) else float(v)) for c, v in zip(M.cols, M.X[i])}
        d.update({c: (None if np.isnan(M.L[i, j]) else float(M.L[i, j])) for c, j in li.items()})
        # flag-only fields (blend_model.FLAG_ONLY: rain_mm), never member columns: the scorer makes the derived
        # inputs from them, as it does live (reports/rain_switch_build.md)
        d.update({c: (None if np.isnan(M.flags[i, j]) else float(M.flags[i, j]))
                  for j, c in enumerate(getattr(M, "flag_names", ()))})
        d.update({c: (None if np.isnan(Rr[i, j]) or not use[i] else float(Rr[i, j])) for c, j in zip(want, rj)})
        d.update(pid=str(M.pid[i]), pos=I.pos, season=int(M.season[i]), week=int(M.week[i]), team=str(M.team[i]))
        out.append(d)
    return out


def stored_numbers(I):
    """The bake-off / ranks-test numbers the exports must reproduce (rows of the target seasons)."""
    import champcheck as C
    pos, M = I.pos, I.M
    out = {"champ": I.wf("champ"), "L2": I.wf("L2"), "M1": I.wf("M1")}
    cm = C.CC / f"champ_mean_{pos}.npy"
    if cm.exists():
        out["champ_mean"] = np.load(cm)
    for n in ("L3", "H1", "H5", "A4"):
        if pos == "RB":
            out[n] = I.wf(n)
    out["R3m"] = I.wf("R3m")
    ser = {"WR": ["E4", "R3"], "TE": ["E6", "R3"], "RB": ["E3", "R3", "E6"]}[pos]
    for n in ser:
        p = I.wf(n)
        out[n] = p
        out[n + "+s"] = C.shift(M, p)
    has = I.served_rank()
    alt, later = {"WR": ("E4", "E4"), "TE": ("E6", "E6"), "RB": ("E3", "E6")}[pos]
    out["ship"] = np.where(has, out["R3+s"], out[alt + "+s"])
    out["ship_unshifted"] = np.where(has, out["R3"], out[alt])
    out["later"] = out[later + "+s"]
    return out


def parity(seasons_weeks, positions, out=None, root=None):
    """Exports as of each week, scored by the standard-library scorer on that week's history rows, against the
    stored walk-forward numbers. Restartable: exports on disk are re-used."""
    res_file = WORK / "parity.json"
    res = json.loads(res_file.read_text()) if res_file.exists() else {}
    for pos in positions:
        I = Inputs(pos, root)
        ref = stored_numbers(I)
        M = I.M
        for s, w in seasons_weeks:
            key = f"{pos}_{s}_{w}"
            if key in res:
                continue
            idx = np.where(M.test(s, w))[0]
            if not len(idx):
                continue
            f = export_path(pos, s, w, out)
            if f.exists():
                t = time.time()
                exp = json.loads(gzip.decompress(f.read_bytes()))
                tfit = None
            else:
                exp, tfit = fit(pos, s, w, I=I)
                write(exp, f)
            model = BM.load(exp, build=(s, w))
            rows = hist_rows(I, idx)
            t = time.time()
            sc = model.score(rows)
            t_score = time.time() - t
            r = {"rows": len(idx), "export_kb": round(f.stat().st_size / 1024, 1), "score_s": round(t_score, 3),
                 "fit_s": tfit}
            for name, arr in ref.items():
                got = []
                for j, i in enumerate(idx):
                    o = sc[rows[j]["pid"]]
                    v = _pick(o, name)
                    if v is None or np.isnan(arr[i]):
                        continue
                    got.append(abs(v - float(arr[i])))
                if got:
                    r[name] = {"max_abs": max(got), "n": len(got)}
            res[key] = r
            res_file.parent.mkdir(parents=True, exist_ok=True)
            res_file.write_text(json.dumps(res, indent=1, sort_keys=True))
            log(key, json.dumps({k: (v["max_abs"] if isinstance(v, dict) and "max_abs" in v else v) for k, v in r.items()}))
    return res


def _pick(o, name):
    """The scorer's number that matches a stored series name."""
    m = o["members"]
    if name in m:
        return m[name]
    if name == "champ_mean":
        return o.get("champ_mean")
    if name == "ship":
        return o["median"]
    if name == "ship_unshifted":
        return o["unshifted"]
    if name == "later":
        return o["later"]["median"]
    return o.get("series", {}).get(name)


def current(s, w, positions=("RB", "WR", "TE"), out=MODELS, root=None):
    """The exports the live build would read this week: data/models/blend_<pos>/ (blend_model.save)."""
    sizes = {}
    for pos in positions:
        exp, tm = fit(pos, s, w, root)
        p = write(exp, BM.model_path(pos, out))
        sizes[pos] = {"kb": round(sum(f.stat().st_size for f in p.glob("*.json")) / 1024, 1), "fit_s": tm}
    return sizes


# ----------------------------------------------------------------------------------------------- walk-forward file
def _dump_store(st):
    return gzip.compress(json.dumps(st, sort_keys=True, separators=(",", ":")).encode(), mtime=0)


def _write_store(I, st):
    f = I.wf_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_bytes(_dump_store(st))
    tmp.rename(f)
    I._store, I._wf = None, {}
    return f


def freeze(pos, root=None, wf_dir=None, until=None):
    """The bake-off's units, keyed by (season, week, player), into the keyed walk-forward file. Run on the matrix the
    units were built on (before the matrix is rebuilt with a new week). until=(s, w): only rows before that week
    (for a from-scratch rebuild of later weeks with `extend`)."""
    I = Inputs(pos, root, wf_dir)
    if I.wf_file().exists():
        raise SystemExit(f"{I.wf_file()} exists; freeze writes it once (remove it by hand to redo)")
    M = I.M
    keep = np.ones(M.n, bool) if until is None else ((M.season < until[0]) | ((M.season == until[0]) & (M.week < until[1])))
    series, weeks = {}, {}
    names = sorted(set(WF_NAMES) | {n for t in TARGETS for n in picks("RB", t)})   # + earlier seasons' RB picks
    for name in names:
        p = I.units(name)
        k = keep & ~np.isnan(p)
        if not k.any():
            continue
        series[name] = {wf_key(a, b, c): float(v) for a, b, c, v in zip(M.season[k], M.week[k], M.pid[k], p[k])}
        for a, b in set(zip(M.season[k].tolist(), M.week[k].tolist())):
            weeks[f"{a}|{b}"] = {"source": "bake-off units"}
    params = {}
    for name in CHOSEN:
        for t in TARGETS:
            try:
                params.setdefault(name, {})[str(t)] = _choose_units(I, name, t)
            except (FileNotFoundError, TypeError, ValueError):
                pass
    st = {"format": WF_FORMAT, "pos": pos, "series": series, "weeks": weeks, "params": params}
    f = _write_store(I, st)
    log(pos, "froze", {n: len(v) for n, v in series.items()}, f)
    return f


def extend(pos, s, w, root=None, wf_dir=None, I=None, force=False):
    """Appends week (s, w)'s walk-forward numbers to the keyed file: the export as of (s, w) scores that week's
    graded rows. Needs the week's games in the store and the matrix rebuilt. Restartable: a week already in the
    file is skipped (force: recomputed). Returns the summary."""
    I = I or Inputs(pos, root, wf_dir)
    st = I.store()
    if st is None:
        raise WalkForwardGap(f"no keyed walk-forward file at {I.wf_file()}: run `train_blend.py freeze {pos}` first")
    tag = f"{s}|{w}"
    if tag in st["weeks"] and not force:
        log(pos, s, w, "already in the walk-forward file")
        return st["weeks"][tag]
    M = I.M
    idx = np.where(M.test(s, w))[0]
    if not len(idx):
        raise WalkForwardGap(f"{pos}: the matrix has no graded rows for {s} week {w}: rebuild the store rows and the "
                             f"matrix for it first")
    exp, _ = fit(pos, s, w, I=I)
    model = BM.load(exp, build=(s, w))
    rows = hist_rows(I, idx)
    sc = model.score(rows)
    if sc.warnings:
        raise WalkForwardGap(f"{pos} {s} W{w}: " + "; ".join(sc.warnings))
    rec = exp["recipes"]
    specs = {}
    for r in (rec["this_week"], rec["later"]):
        for spec in (r.values() if "kind" not in r else [r]):
            specs[spec["series"]] = spec
    fam = (picks(pos, s) if pos == "RB" else ["L2", "M1"]) if "R3m" in exp["members"] else []
    out = {}
    for row in rows:
        key = wf_key(s, w, row["pid"])
        o = sc[row["pid"]]
        mem = dict(o["members"])
        for n, v in mem.items():
            if v is not None:           # champ too: read only where the matrix's own champion column is empty
                out.setdefault(n, {})[key] = float(v)
        closed = bool(fam) and pos in RANK_WEIGHT and mem.get("R3m") is None   # no fresh rank: R3 is the rank-free number
        if fam and mem.get("R3m") is None:      # the ranks test's fill: the mean of the champion and the family
            mem["R3m"] = sum(mem[n] for n in ["champ"] + fam) / (1 + len(fam))
        for name, spec in specs.items():
            v = BM.apply_spec(rec["this_week"]["unranked"] if closed and name == "R3" else spec, mem, row)
            if v is not None:
                out.setdefault(name, {})[key] = float(v)
    for name, vals in out.items():
        st["series"].setdefault(name, {}).update(vals)
    sha = hashlib.sha256(dump(exp)).hexdigest()[:16]
    st["weeks"][tag] = {"source": "extend", "export_sha256": sha, "rows": int(len(idx)),
                        "series": sorted(out)}
    if fam and pos in RANK_WEIGHT:              # the rank member's weight that week (for the record)
        st["weeks"][tag]["rank_weight"] = rec["this_week"]["ranked"]["rank_weight"]
    if BM.INPUT_EXTRA.get(pos):                 # the week's own inputs tag (blend_model.wf_input_problem)
        st["weeks"][tag]["inputs"] = BM.input_tag(pos)
    _write_store(I, st)
    log(pos, s, w, "extended", len(idx), "rows", sorted(out))
    return st["weeks"][tag]


def _flat(x, path=""):
    """Every number in a nested export, by path (for max-difference reports)."""
    if isinstance(x, dict):
        for k in sorted(x):
            yield from _flat(x[k], f"{path}/{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from _flat(v, f"{path}[{i}]")
    elif isinstance(x, (int, float)) and not isinstance(x, bool):
        yield path, float(x)


def extend_check(pos, s, w, root=None):
    """The `extend` proof on data already covered: two from-scratch rebuilds of week (s, w) (units frozen before
    it, then `extend`) must be byte-identical; their numbers are compared with the bake-off's stored ones for that
    week, and the export as of (s, w + 1) fitted from the rebuilt file with the one fitted from the frozen units."""
    import shutil
    base = WORK / "wf_check" / pos
    files = []
    for tag in ("a", "b"):
        d = base / tag
        if d.exists():
            shutil.rmtree(d)
        freeze(pos, root, d, until=(s, w))
        extend(pos, s, w, root, d)
        files.append(d / f"{pos}.json.gz")
    res = {"byte_identical_rebuilds": files[0].read_bytes() == files[1].read_bytes(),
           "sha256": hashlib.sha256(files[0].read_bytes()).hexdigest()[:16]}
    ref = Inputs(pos, root)
    new = Inputs(pos, root, base / "a")
    M = ref.M
    k = M.test(s, w)
    diffs = {}
    for name in sorted(new.store()["weeks"][f"{s}|{w}"]["series"]):
        a, b = ref.wf(name)[k], new.wf(name)[k]
        both = ~np.isnan(a) & ~np.isnan(b)
        diffs[name] = {"rows": int(both.sum()), "only_stored": int((~np.isnan(a) & np.isnan(b)).sum()),
                       "only_rebuilt": int((np.isnan(a) & ~np.isnan(b)).sum()),
                       "max_abs": float(np.abs(a[both] - b[both]).max()) if both.any() else None,
                       "exact": int((a[both] == b[both]).sum())}
    res["week_vs_stored"] = diffs
    e_ref, _ = fit(pos, s, w + 1, I=ref)
    e_new, _ = fit(pos, s, w + 1, I=new)
    fa, fb = dict(_flat(e_ref)), dict(_flat(e_new))
    dif = {pth: abs(fa[pth] - fb.get(pth, float("nan"))) for pth in fa if fa[pth] != fb.get(pth)}
    res["next_export"] = {"byte_identical": dump(e_ref) == dump(e_new), "numbers": len(fa),
                          "numbers_differing": len(dif), "max_abs": max(dif.values()) if dif else 0.0,
                          "worst": sorted(dif, key=dif.get)[-3:],
                          "trees_identical": all(e_ref["members"][n] == e_new["members"][n]
                                                 for n, m in e_ref["members"].items() if m["kind"] == "trees")}
    out = WORK / f"extend_check_{pos}_{s}_{w}.json"
    out.write_text(json.dumps(res, indent=1, sort_keys=True))
    log(pos, json.dumps(res)[:400])
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("fit")
    a.add_argument("pos")
    a.add_argument("season", type=int)
    a.add_argument("week", type=int)
    a.add_argument("--out")
    a.add_argument("--root")
    b = sub.add_parser("parity")
    b.add_argument("season", type=int)
    b.add_argument("w0", type=int)
    b.add_argument("w1", type=int)
    b.add_argument("pos", nargs="*", default=["WR", "TE", "RB"])
    c = sub.add_parser("current")
    c.add_argument("season", type=int)
    c.add_argument("week", type=int)
    c.add_argument("pos", nargs="*", default=["RB", "WR", "TE"])
    f = sub.add_parser("freeze")
    f.add_argument("pos", nargs="*", default=["RB", "WR", "TE"])
    f.add_argument("--until", nargs=2, type=int)
    f.add_argument("--wf-dir")
    e = sub.add_parser("extend")
    e.add_argument("pos")
    e.add_argument("season", type=int)
    e.add_argument("week", type=int)
    e.add_argument("--wf-dir")
    e.add_argument("--force", action="store_true")
    e.add_argument("--root")
    ec = sub.add_parser("extend-check")
    ec.add_argument("pos")
    ec.add_argument("season", type=int)
    ec.add_argument("week", type=int)
    g = sub.add_parser("guards")
    g.add_argument("season", type=int)
    g.add_argument("week", type=int)
    g.add_argument("pos", nargs="*", default=["RB", "WR", "TE"])
    g.add_argument("--root")
    k = sub.add_parser("check")
    k.add_argument("pos")
    k.add_argument("season", type=int)
    k.add_argument("week", type=int)
    k.add_argument("--root")
    f.add_argument("--root")
    c.add_argument("--root")
    x = ap.parse_args(argv)
    if x.cmd == "freeze":
        for pos in x.pos:
            freeze(pos, x.root, wf_dir=x.wf_dir, until=tuple(x.until) if x.until else None)
    elif x.cmd == "extend":
        print(json.dumps(extend(x.pos, x.season, x.week, x.root, wf_dir=x.wf_dir, force=x.force)))
    elif x.cmd == "extend-check":
        extend_check(x.pos, x.season, x.week)
    elif x.cmd == "check":
        I = Inputs(x.pos, x.root)
        gaps = coverage(I, x.season, x.week)
        print(json.dumps(gaps) if gaps else "covered")
    elif x.cmd == "fit":
        exp, _ = fit(x.pos, x.season, x.week, x.root)
        print(write(exp, export_path(x.pos, x.season, x.week, x.out)))
    elif x.cmd == "parity":
        parity([(x.season, w) for w in range(x.w0, x.w1 + 1)], x.pos)
    elif x.cmd == "guards":
        print(json.dumps(add_guards(x.season, x.week, x.pos, root=x.root), indent=1))
    elif x.cmd == "current":
        print(json.dumps(current(x.season, x.week, x.pos, root=x.root), indent=1))


if __name__ == "__main__":
    main()
