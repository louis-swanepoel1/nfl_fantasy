"""K/DEF priors derived (job 3 of "every number derived"; reports/research_kdef_priors.md,
reports/registry/kdef_priors_20261228.jsonl): the one walk and the one scorer tasks 1-3 share.

    import kd_walk as KD
    lab = KD.Lab()                                    # the wide window's rows (2012-26), both kick histories
    base = lab.control("K")                           # today's served K number, saved under .cache/kdefpriors/
    arm = lab.predict("K", {"own_model.K_SKILL_K": 40.0})          # an own_model kicker constant changed
    arm = lab.predict("DEF", patch=my_patch, tag="nq16")           # a caller's re-made row fields
    res = KD.score(lab, "K", base, arm)               # miss size, pick-right, protocol.verdict

Research only: offline, numpy, reads .cache, writes only .cache/kdefpriors/. No build loads this.

THE WALK IS NOT NEW. Predictions come from own_model_eval.walk_window on history_window.Window("wide"): seasons
from 2021 exactly as own_model_eval.walk (today's rows, fitted on 2020+), seasons 2013-2020 on the wide rows
(.cache/longhist/rows_2012..2020.json.gz) fitted from 2012. The served K and DEF number is own_model's Base
(OM.FEATURES, FIT_MODE, RIDGE as on this branch): no Blend at K or DEF. An arm is fitted AND predicted on its own
re-made fields; `predict_only=True` fits on today's fields and re-makes only the predicted rows (the registered
diagnostic).

WHAT AN ARM MAY CHANGE
- `settings`: {"own_model.K_*": value}. Every K_* constant reaches the served number only through om_k_ppa
  (own_model.k_fields), so the arm re-makes that one field for every K row with own_model's own code (KickIndex,
  k_fields) under the constant, exactly as Stage 11's refields does for all om_* fields (asserted: at today's
  constants the re-made field equals the stored one on every K row). Two harness-only settings:
  "K_LONG_SHARE": "league" (the 50+ share of own_model.K_LONG_PRIOR read from the league's 50+ share over the
  K_SEASONS seasons before the row's season, point-in-time) and "K_BUCKET_D": "pit" (each bucket's typical try =
  the mean try distance in that bucket over the same earlier seasons). Any other own_model constant: use Stage 11's
  refields (six seasons only) and hand the columns in through `patch`.
- `patch(lab) -> {field name: array over lab.D rows}`: a caller's re-made columns (def_nq_late, elim_late, a
  def_rates window ...). Give `tag`, the cache key.

KICK HISTORY (K_SEASONS = 3 asks for three seasons of kicks before the row's season)
- Wide rows read a history from 2012: 2013 has one earlier season of kicks (2012), 2014 two, 2015-2020 all three.
- Today's rows (2021-26) read today's history, which starts in 2020 (protocol.FIRST_SEASON), as the live build's
  does: 2021 has one earlier season, 2022 two, 2023-26 three. A K_SEASONS above 3 can only differ from 3 in
  2016-2020 and 2024-26 (4), 2017-2020 and 2025-26 (5), and so on; the grid says so.

SCORING (the registered method): paired MAE against the points scored, row by row, SE clustered by team-game
(stats.paired_diff, unrounded), per season and pooled at equal season weight; pick-right on close pairs
(pairwise.hit_rate, group = (season, week, position), close 3.0), the difference with a bootstrap SE over
season-weeks (1,000 resamples, seed 20261228); protocol.verdict on the sound path, seasons 2021-26 in the season
check, 2013-2020 pooled only. Targeted rows = the served number moves 0.05 points or more (all targeted rows
pooled row by row, clustered by team-game).
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
for _d in ("scripts", "scripts/dev/longhist", "scripts/dev/seasonwt"):
    if str(ROOT / _d) not in sys.path:
        sys.path.insert(0, str(ROOT / _d))

import history_window as HW  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import pairwise as PW  # noqa: E402
import protocol as P  # noqa: E402
from stats import paired_diff  # noqa: E402

OUT = Path(os.environ.get("KDP_OUT", ROOT / ".cache" / "kdefpriors"))
W = HW.Window("wide")
SIX = list(P.ADOPT_SEASONS)
SEED, BOOT = 20261228, 1000
MOVE = 0.05                   # targeted rows: the served number moves this much or more
K_FIELD = "om_k_ppa"
K_TODAY = {n: getattr(OM, n) for n in ("K_SEASONS", "K_DECAY", "K_SKILL_K", "K_LONG_PRIOR", "K_TEAM_GAMES",
                                       "K_TEAM_PRIOR", "K_BUCKET_D")}
HARNESS_KEYS = ("K_LONG_SHARE", "K_BUCKET_D_MODE")
SOUND = ("a prior, window or shrinkage read from the data it governs, chosen only on earlier seasons")
RAW_WIDE = ROOT / ".cache" / "seasonwt" / "raw"


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def _kick_rows(folder: Path, seasons) -> dict:
    keep = ("position", "season_type", "week", "player_id", "team", "fg_made_list", "fg_missed_list",
            "fg_blocked_list")
    out = {}
    for s in seasons:
        with (folder / f"stats_player_week_{s}.csv").open(newline="") as fh:
            out[s] = [{k: r.get(k, "") for k in keep} for r in csv.DictReader(fh) if r.get("position") == "K"]
    return out


class PitKicks(OM.KickIndex):
    """own_model.KickIndex with the two harness-only readings (see the module docstring). Off (the default) it is
    KickIndex itself."""
    long_share = None       # "league": K_LONG_PRIOR's share = the league's 50+ share before the row's season
    bucket_mode = None      # "pit": K_BUCKET_D = mean try distance per bucket before the row's season

    def bucket_d(self, s: int):
        key = ("bd", s, OM.K_SEASONS)
        if key not in self._curve:
            tot, n = [0.0, 0.0, 0.0], [0, 0, 0]
            for v in self.kicker.values():
                for (ys, _), _, tr in v:
                    if s - OM.K_SEASONS <= ys < s:
                        for d, _ in tr:
                            b = OM._k_bucket(d)
                            tot[b] += d
                            n[b] += 1
            self._curve[key] = tuple(tot[i] / n[i] if n[i] >= 30 else K_TODAY["K_BUCKET_D"][i] for i in range(3))
        return self._curve[key]


def k_ppa(kicks: PitKicks, gsis, team, s, w, implied, scoring) -> float:
    """own_model.k_fields' om_k_ppa, with the harness-only readings set for this row's season."""
    saved = (OM.K_LONG_PRIOR, OM.K_BUCKET_D)
    try:
        if kicks.long_share == "league":
            OM.K_LONG_PRIOR = (OM.K_LONG_PRIOR[0], kicks.curve(s)[2][2])
        if kicks.bucket_mode == "pit":
            OM.K_BUCKET_D = kicks.bucket_d(s)
        return OM.k_fields(kicks, gsis, team, s, w, implied, scoring)[K_FIELD]
    finally:
        OM.K_LONG_PRIOR, OM.K_BUCKET_D = saved


def arm_key(pos, settings, tag, predict_only) -> str:
    raw = json.dumps([pos, sorted((settings or {}).items()), tag, bool(predict_only)], sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


class SwitchCols:
    """own_model_eval.Cols over two sets of columns: `fit` while a model is fitted, `pred` while it predicts."""

    def __init__(self, fit, pred):
        self.fit, self.pred, self.mode = fit, pred, "fit"
        self.D = fit.D

    def __getattr__(self, name):
        return getattr(self.pred if self.__dict__["mode"] == "pred" else self.fit, name)


class Lab:
    def __init__(self, positions=("K", "DEF")):
        OUT.mkdir(parents=True, exist_ok=True)
        t = time.time()
        import derived_kdef
        if derived_kdef.ON:      # shipped on since 28 Dec 2026: the harness measures against today's constants
            derived_kdef.ON = False
            log("derived_kdef.ON held off in this process (the harness measures against today's constants)")
        os.environ.setdefault("STAGE11_OUT", str(OUT))
        sys.path.insert(0, str(ROOT / "scripts" / "dev" / "stage11"))
        import run as S11
        real = E.augmented_rows            # Stage 11's rows_private: the shared row cache is read, never rewritten
        E.augmented_rows = lambda log=print: S11.rows_private(log=lambda *a: None)
        try:
            self.D, self.cols, self.rows = E.window_data(W, log=lambda *a: None)
        finally:
            E.augmented_rows = real
        D = self.D
        self.n_today = int((~D.is_wide).sum())
        self.use = D.graded & E.scored_rows(D, W)
        self.positions = positions
        import fs_facts
        self.scoring = fs_facts.league_scoring(E.CACHE)
        self._kicks = None
        self.code = hashlib.sha256((ROOT / "scripts" / "own_model.py").read_bytes()).hexdigest()[:12]
        log(f"lab: {D.n} rows ({self.n_today} today's) in {time.time() - t:.0f}s")

    # ------------------------------------------------------------------ kick histories
    def kicks(self):
        """(today's history 2020+, the wide history 2012-2020): made afresh per call so a changed K_SEASONS never
        reads a cached league curve."""
        if self._kicks is None:
            self._kicks = (_kick_rows(E.CACHE, E.SEASONS), _kick_rows(RAW_WIDE, range(2012, 2021)))
        return PitKicks(self._kicks[0]), PitKicks(self._kicks[1])

    def k_rows(self):
        if not hasattr(self, "_k_rows"):
            ids = E.sleeper_to_gsis()
            self._k_rows = [(i, r.get("gsis") or ids.get(r.get("sleeper_id") or ""), r.get("team"), r["season"],
                             r["week"], OM._num(r.get("implied"), 22.0), bool(r.get("_wide")))
                            for i, r in enumerate(self.rows) if r.get("pos") == "K"]
        return self._k_rows

    def k_col(self, settings: dict | None) -> np.ndarray:
        """om_k_ppa for every row under `settings` (non-K rows keep the stored column)."""
        st = {k.split(".", 1)[1] if k.startswith("own_model.") else k: v for k, v in (settings or {}).items()}
        bad = [k for k in st if k not in K_TODAY and k not in HARNESS_KEYS]
        if bad:
            raise NotImplementedError(f"{bad}: not a kicker constant; re-make its fields (Stage 11 refields) and "
                                      "pass them through patch=")
        saved = {k: getattr(OM, k) for k in K_TODAY}
        col = self.cols.col(K_FIELD).copy()
        try:
            for k, v in st.items():
                if k in K_TODAY:
                    setattr(OM, k, v)
            today, wide = self.kicks()
            for kx in (today, wide):
                kx.long_share, kx.bucket_mode = st.get("K_LONG_SHARE"), st.get("K_BUCKET_D_MODE")
            for i, g, team, s, w, imp, is_wide in self.k_rows():
                col[i] = k_ppa(wide if is_wide else today, g, team, s, w, imp, self.scoring)
        finally:
            for k, v in saved.items():
                setattr(OM, k, v)
        return col

    def k_career(self) -> np.ndarray:
        """Field-goal tries of his career before the row's week (the history the row could read); NaN off K."""
        out = np.full(self.D.n, np.nan)
        today, wide = self.kicks()
        for i, g, team, s, w, imp, is_wide in self.k_rows():
            kx = wide if is_wide else today
            out[i] = sum(len(tr) for (ys, yw), _, tr in kx.kicker.get(g or "", []) if (ys, yw) < (s, w))
        return out

    # ------------------------------------------------------------------ the walk
    def _cols(self, over: dict):
        c = E.Cols.__new__(E.Cols)
        c.D, c.clean, c.cache = self.cols.D, self.cols.clean, dict(self.cols.cache)
        c.cache.update(over)
        return c

    def walk(self, pos: str, over: dict | None = None, predict_only: bool = False, ridge=None) -> np.ndarray:
        """own_model_eval.walk_window at one position with `over` columns replacing the stored ones."""
        for n in OM.FEATURES[pos]:
            self.cols.col(n)
        arm = self._cols(over or {})
        if not predict_only:
            return E.walk_window(self.D, arm, lambda p: OM.FEATURES[p], W, positions=(pos,), ridge=ridge)
        sw, real = SwitchCols(self.cols, arm), E.predict_gated

        def pred(D, cols, *a, **k):
            sw.mode = "pred"
            try:
                return real(D, cols, *a, **k)
            finally:
                sw.mode = "fit"
        E.predict_gated = pred
        try:
            return E.walk_window(self.D, sw, lambda p: OM.FEATURES[p], W, positions=(pos,), ridge=ridge)
        finally:
            E.predict_gated = real

    def predict(self, pos: str, settings: dict | None = None, patch=None, tag: str | None = None,
                predict_only: bool = False, ridge=None, cache: bool = True) -> np.ndarray:
        """Per-row served predictions at `pos` under an arm (NaN off the scored rows of that position)."""
        if patch is not None and not tag:
            raise ValueError("a patch needs a tag (its cache key)")
        key = arm_key(pos, settings, [tag, self.code, ridge], predict_only)
        f = OUT / f"pred_{pos}_{key}.npy"
        if cache and f.exists():
            return np.load(f)
        over = {}
        if settings:
            if pos != "K":
                raise NotImplementedError("own_model K_* settings move K rows only")
            over[K_FIELD] = self.k_col(settings)
        if patch is not None:
            over.update(patch(self))
        out = self.walk(pos, over, predict_only, ridge)
        if cache:
            np.save(f, out)
        return out

    def control(self, pos: str, ridge=None) -> np.ndarray:
        f = OUT / (f"control_{pos}.npy" if ridge is None else f"control_{pos}_ridge.npy")
        if f.exists() and ridge is None:
            return np.load(f)
        out = self.walk(pos, {}, ridge=ridge)
        np.save(f, out)
        return out

    def mask(self, pos: str, seasons=None) -> np.ndarray:
        seasons = list(seasons or P.seasons_for(pos, wide=True))
        return self.use & (self.D.pos == pos) & np.isin(self.D.season, seasons)


# ---------------------------------------------------------------------- acceptance
def acceptance(lab: Lab, pos: str) -> dict:
    """The control against itself is exactly 0; 2021-26 equals the six-season harness to the bit; the wide walk
    equals the saved wide control."""
    D, base = lab.D, lab.control(pos)
    k = D.pos == pos
    out = {}
    f6, fw = E.LONGHIST / "default_new.npz", E.LONGHIST / "pred_wide_control.npy"
    if f6.exists():
        six = np.load(f6, allow_pickle=False)["base"]
        k6 = k[:lab.n_today] & np.isin(D.season[:lab.n_today], SIX)
        out["equals_six_season_walk_2021_26"] = bool(np.array_equal(base[:lab.n_today][k6], six[k6], equal_nan=True))
        out["six_rows"] = int((k6 & ~np.isnan(six)).sum())
    if fw.exists():
        saved = np.load(fw)
        out["equals_saved_wide_control"] = bool(len(saved) == D.n and np.array_equal(base[k], saved[k], equal_nan=True))
    s = score(lab, pos, base, base.copy(), boot=0)
    out["control_zero"] = all(v["gain"] == 0 and v["se"] == 0 for v in s["seasons"].values()) \
        and s["pooled"]["gain"] == 0
    out["seasons"] = sorted(s["seasons"])
    out["mae"] = {y: v["mae_a"] for y, v in s["seasons"].items()}
    if pos == "K":
        col, st = lab.k_col({}), lab.cols.col(K_FIELD)
        ii = [r[0] for r in lab.k_rows()]
        out["k_field_remade_max_abs_diff"] = float(np.abs(col[ii] - st[ii]).max())
    return out


# ---------------------------------------------------------------------- scoring
def compare(D, a, b, m) -> dict:
    """Is b more accurate than a on rows m (+ = b better)? Unrounded; SE clustered by team-game."""
    m = m & ~np.isnan(a) & ~np.isnan(b)
    if not m.any():
        return {"n": 0}
    d = paired_diff((a[m] - D.actual[m]).tolist(), (b[m] - D.actual[m]).tolist(), D.cluster[m].tolist())
    se = d["se"]
    z = None if se is None else (d["mean"] / se if se else (0.0 if d["mean"] == 0 else None))
    return {"n": d["n"], "mae_a": d["loss_a"], "mae_b": d["loss_b"], "gain": d["mean"], "se": se, "z": z,
            "pct": d["mean"] / d["loss_a"] if d["loss_a"] else None}


def pool(per: dict) -> dict:
    """Equal season weights over independent seasons (unrounded; protocol.pooled's formula). A season whose SE
    cannot be estimated (one team-game: a thin cell) is left out."""
    ss = sorted(s for s in per if per[s].get("n") and per[s].get("se") is not None)
    n = len(ss)
    if not n:
        return {"gain": 0.0, "se": 0.0, "z": None, "pct": None, "pct_se": None, "mae_a": None, "mae_b": None, "n": 0,
                "seasons": 0}
    gain = sum(per[s]["gain"] for s in ss) / n
    mae = sum(per[s]["mae_a"] for s in ss) / n
    se = math.sqrt(sum(per[s]["se"] ** 2 for s in ss)) / n
    return {"gain": gain, "se": se, "z": (gain / se if se else (0.0 if gain == 0 else None)), "pct": gain / mae,
            "pct_se": se / mae, "mae_a": mae, "mae_b": sum(per[s]["mae_b"] for s in ss) / n,
            "n": sum(per[s]["n"] for s in ss), "seasons": n}


def group_hits(D, pred, m, close) -> dict:
    """{(season, week): (close pairs, close hits, pairs, hits)} from pairwise.hit_rate, one group at a time."""
    groups = defaultdict(list)
    for i in np.where(m & ~np.isnan(pred))[0]:
        groups[(int(D.season[i]), int(D.week[i]))].append((0, float(pred[i]), float(D.actual[i])))
    out = {}
    for g, rows in groups.items():
        h = PW.hit_rate(rows, close=close)
        out[g] = (h["close_pairs"], (h["close_hit"] or 0.0) * h["close_pairs"], h["pairs"], (h["hit"] or 0.0) * h["pairs"])
    return out


def pick_right(D, a, b, m, close=PW.CLOSE, boot=BOOT, seed=SEED) -> dict:
    """Close-pair pick-right of a (today) and b (the arm), b - a, bootstrap SE over season-weeks."""
    m = m & ~np.isnan(a) & ~np.isnan(b)
    ha, hb = group_hits(D, a, m, close), group_hits(D, b, m, close)
    gs = sorted(ha)
    if not gs:
        return {"n_groups": 0}
    A, B = np.array([ha[g] for g in gs], float), np.array([hb[g] for g in gs], float)

    def rate(x, c0):
        return x[:, c0 + 1].sum() / x[:, c0].sum() if x[:, c0].sum() else float("nan")
    out = {"groups": len(gs), "close": close, "close_pairs_today": int(A[:, 0].sum()),
           "close_pairs_arm": int(B[:, 0].sum()), "today": rate(A, 0), "arm": rate(B, 0),
           "diff": rate(B, 0) - rate(A, 0), "all_today": rate(A, 2), "all_arm": rate(B, 2),
           "all_diff": rate(B, 2) - rate(A, 2)}
    if boot:
        rng = np.random.default_rng(seed)
        idx = rng.integers(0, len(gs), size=(boot, len(gs)))
        sa, sb = A[idx].sum(1), B[idx].sum(1)
        d = sb[:, 1] / sb[:, 0] - sa[:, 1] / sa[:, 0]
        d_all = sb[:, 3] / sb[:, 2] - sa[:, 3] / sa[:, 2]
        out["se"] = float(np.nanstd(d, ddof=1))
        out["all_se"] = float(np.nanstd(d_all, ddof=1))
        out["z"] = out["diff"] / out["se"] if out["se"] else (0.0 if out["diff"] == 0 else None)
        out["all_z"] = out["all_diff"] / out["all_se"] if out["all_se"] else (0.0 if out["all_diff"] == 0 else None)
    return out


def score(lab: Lab, pos: str, base, arm, seasons=None, mask=None, boot=BOOT, sound=SOUND, close=PW.CLOSE) -> dict:
    """Arm against today's on the position's scored rows: per-season and pooled miss size, targeted rows,
    close-pair pick-right, protocol.verdict (sound path, the season check, pre-2021 seasons pooled only).
    seasons: default the wide window's (2013-26); SIX for the six_season_only diagnostic."""
    D = lab.D
    seasons = list(seasons or P.seasons_for(pos, wide=True))
    m = lab.mask(pos, seasons)
    if mask is not None:
        m = m & mask
    per = {}
    for s in seasons:
        c = compare(D, base, arm, m & (D.season == s))
        if c.get("n"):
            per[s] = c
    if not per:
        return {"n": 0, "seasons": {}}
    ok = m & ~np.isnan(base) & ~np.isnan(arm)
    moved = ok & (np.abs(np.nan_to_num(arm) - np.nan_to_num(base)) >= MOVE)
    tgt = compare(D, base, arm, moved) if moved.any() else {"n": 0}
    subset = {"gain": tgt["gain"], "se": tgt["se"], "z": tgt["z"], "n": tgt["n"], "pct": tgt["pct"]} if tgt.get("n") \
        else None
    po = P.pooled_only_seasons(tuple(per))
    v = P.verdict(per, subset=subset, sound=sound, seasons=tuple(sorted(per)), pooled_only=po)
    pr = pick_right(D, base, arm, m, close=close, boot=boot)
    six = {s: d for s, d in per.items() if s >= P.POOLED_ONLY_BEFORE}
    out = {"pos": pos, "seasons": per, "pooled": pool(per), "pooled_2021_26": pool(six) if six else None,
           "targeted": tgt, "moved_rows": int(moved.sum()), "rows": int(ok.sum()), "pick_right": pr,
           "verdict": {k: v.get(k) for k in ("adopt", "verdict", "path", "reasons", "season_block", "guard",
                                            "pooled", "pooled_only")},
           "pick_ok": (pr.get("z") is None or pr["z"] >= -1)}
    out["passes"] = bool(v.get("adopt")) and out["pick_ok"]
    return out


# ---------------------------------------------------------------------- nested pick and the three readings
def season_mae(lab: Lab, pos: str, pred, seasons, mask=None) -> dict:
    D, m = lab.D, lab.mask(pos, seasons)
    if mask is not None:
        m = m & mask
    out = {}
    for s in seasons:
        k = m & (D.season == s) & ~np.isnan(pred)
        if k.any():
            out[s] = float(np.abs(pred[k] - D.actual[k]).mean())
    return out


def best_value(mae_by_value: dict, seasons, today, order=None):
    """The grid value with the lowest equal-season-weight MAE over `seasons`; ties: nearest today's, then the
    lower. order: {value: sortable position} for non-numeric grids."""
    order = order or {v: v for v in mae_by_value}
    sc = {v: sum(m[s] for s in seasons) / len(seasons) for v, m in mae_by_value.items()
          if all(s in m for s in seasons)}
    lo = min(sc.values())
    tied = [v for v, x in sc.items() if x <= lo + 1e-12]
    return min(tied, key=lambda v: (abs(order[v] - order[today]), order[v]))


def nested(lab: Lab, pos: str, preds: dict, today, seasons=None, order=None, mask=None) -> dict:
    """preds: {grid value: predictions} (today's value included = the control). Season Y reads the value with the
    lowest MAE on the scored seasons before Y; the first reads today's. Returns the spliced predictions, each
    season's pick and the pick for the season after the last."""
    seasons = list(seasons or P.seasons_for(pos, wide=True))
    mae = {v: season_mae(lab, pos, p, seasons, mask) for v, p in preds.items()}
    have = [s for s in seasons if s in mae[today]]
    out, picks = np.full(lab.D.n, np.nan), {}
    for j, s in enumerate(have):
        picks[s] = today if j == 0 else best_value(mae, have[:j], today, order)
        k = lab.D.season == s
        out[k] = preds[picks[s]][k]
    return {"pred": out, "picks": picks, "next": best_value(mae, have, today, order), "mae": mae}


def readings(lab: Lab, pos: str, preds: dict, today, seasons=None, order=None, mask=None, boot=BOOT,
             seed=SEED) -> dict:
    """The pooled optimum with a team-game bootstrap interval and the plateau centre (the median grid value whose
    pooled miss is within 1 SE, paired, of the best), seasons at equal weight. `draws` = the bootstrap optimum's
    grid index; team-games are resampled from the position's full frame whatever `mask` (a cell) is, so a cell's
    draws and the pooled draws are joint (the cells' interaction test)."""
    D = lab.D
    seasons = list(seasons or P.seasons_for(pos, wide=True))
    order = order or {v: v for v in preds}
    vals = sorted(preds, key=lambda v: order[v])
    frame = lab.mask(pos, seasons)
    for p in preds.values():
        frame = frame & ~np.isnan(p)
    m = frame if mask is None else frame & mask
    seas = [s for s in seasons if (m & (D.season == s)).any()]
    if not seas:
        return {"n": 0}
    mae = {v: {s: float(np.abs(preds[v][m & (D.season == s)] - D.actual[m & (D.season == s)]).mean()) for s in seas}
           for v in vals}
    best = best_value(mae, seas, today, order)
    plateau = []
    for v in vals:
        per = {s: compare(D, preds[v], preds[best], m & (D.season == s)) for s in seas}
        g = pool(per)
        if v == best or g["se"] == 0 or g["gain"] <= g["se"]:
            plateau.append(v)
    centre = plateau[(len(plateau) - 1) // 2]        # the median; the lower of the two middle values when even
    rng = np.random.default_rng(seed)
    tot, cnt = np.zeros((boot, len(vals))), np.zeros(boot)
    for s in [x for x in seasons if (frame & (D.season == x)).any()]:
        kf = frame & (D.season == s)
        cl, inv_f = np.unique(D.cluster[kf], return_inverse=True)
        idx = rng.integers(0, len(cl), size=(boot, len(cl)))      # drawn for every season of the frame: joint
        k = np.where(m & (D.season == s))[0]
        if not len(k):
            continue
        inv = np.searchsorted(cl, D.cluster[k])
        loss = np.stack([np.abs(preds[v][k] - D.actual[k]) for v in vals], 1)
        cs, cn = np.zeros((len(cl), len(vals))), np.bincount(inv, minlength=len(cl)).astype(float)
        np.add.at(cs, inv, loss)
        n = cn[idx].sum(1)
        ok = n > 0
        tot[ok] += cs[idx].sum(1)[ok] / n[ok][:, None]
        cnt += ok
    draws = (tot / np.maximum(cnt, 1)[:, None]).argmin(1)
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return {"n": int(m.sum()), "seasons": seas, "values": vals,
            "pooled_mae": {str(v): sum(mae[v].values()) / len(seas) for v in vals},
            "optimum": best, "interval95": [vals[int(math.floor(lo))], vals[int(math.ceil(hi))]], "plateau": plateau,
            "plateau_centre": centre, "draws": draws.astype(float),
            "share_at_today": float((draws == vals.index(today)).mean())}


def cell_test(pooled_r: dict, cell_r: dict, min_rows=300) -> dict:
    """A cell keeps its own value only with 300+ rows and an optimum more than 2 SE (joint bootstrap) from the
    pooled one."""
    if not cell_r.get("n"):
        return {"n": 0, "thin": True, "own_value": False}
    diff = cell_r["draws"] - pooled_r["draws"]
    se = float(np.std(diff, ddof=1))
    d = float(np.median(cell_r["draws"]) - np.median(pooled_r["draws"]))
    thin = cell_r["n"] < min_rows
    return {"n": cell_r["n"], "optimum": cell_r["optimum"], "interval95": cell_r["interval95"], "thin": thin,
            "diff_from_pooled_grid_steps": d, "se_diff_grid_steps": se, "own_value": (not thin) and se > 0 and abs(d) > 2 * se}


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items() if k not in ("draws", "pred")}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, np.ndarray):
        return clean(o.tolist())
    if isinstance(o, (np.floating, float)):
        return None if math.isnan(float(o)) else round(float(o), 6)
    if isinstance(o, (np.integer, np.bool_)):
        return o.item()
    return o


if __name__ == "__main__":
    lab = Lab()
    for p in sys.argv[1:] or ["K", "DEF"]:
        t = time.time()
        a = acceptance(lab, p)
        log(p, f"control walked and checked ({time.time() - t:.0f}s)", json.dumps(clean(a)))
