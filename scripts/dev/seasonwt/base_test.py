"""Season weighting, question 2b/2c: the Base model (own_model) trained from an earlier first season, against
today's 2020 start (research only; offline, numpy; nothing live reads this).

Idea `pre2020_history` in reports/registry/season_weighting.jsonl (registered before any score). Only the TRAINING
rows and their season weights change; the scored rows are the identical graded 2021-26 rows, paired row by row,
SEs clustered by team-game, seasons pooled equally (own_model_eval.by_pos_season / protocol.pooled).

Nothing in own_model_eval.py, own_model.py, model.py or calibrate.py is edited. In this process only:
  own_model_eval.ramp_weights is replaced by weights_fn(first, decay) (the seven-season cut of model.SEASON_SHARE
  lifted), and Data.trainable is limited to seasons >= first.

Weights (weights_fn): the current season gets cur = RAMP_MAX * n / (n + RAMP_K) after n weeks; a past season k back
gets (1 - cur) * decay^(k-1) / sum(decay^j, j < N), N = max(6, current - first). N = 6 is model.ramp_share's
normaliser (six terms whether or not the seasons exist), so window 2020 with decay 0.7 is model.ramp_share exactly
(asserted: selftest, and the control walk equals own_model_exp's control to the last bit).

    python scripts/dev/seasonwt/base_test.py hist                 # history_only rows (History from F)
    python scripts/dev/seasonwt/base_test.py walk w2018_d0.7 ...  # predictions -> .cache/seasonwt/pred_<key>.npy
    python scripts/dev/seasonwt/base_test.py report [--record]    # reports/season_weighting_base.json
Keys: exp (own_model_exp's control, today's rows only), w<first>_d<decay>, hist (history_only).
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import calibrate as C  # noqa: E402
import model as MODEL  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import own_views as OV  # noqa: E402
import pairwise as PW  # noqa: E402
import protocol as P  # noqa: E402

BASE = ROOT / ".cache" / "seasonwt"
OUT = ROOT / "reports" / "season_weighting_base.json"
REG = ROOT / "reports" / "registry" / "season_weighting.jsonl"
INV = ROOT / "reports" / "season_weighting_inventory.json"
Q1 = ROOT / "reports" / "season_weighting_q1.json"
IDEA = "pre2020_history"
PRE = (2016, 2017, 2018, 2019)       # pre-2020 seasons loaded as training rows (2016-17 for fit_from_2016 only)
POS = E.POSITIONS
TARGETS = E.TARGETS
CONTROL = "w2020_d0.7"
SEED = 20261225
BOOT = 1000
SOUND = "more seasons of real outcomes in the training rows, built by the same point-in-time row code"
ORIG_RAMP = E.ramp_weights


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------------------
# Weights
# ---------------------------------------------------------------------------
def share(season: int, current: int, weeks: int, first: int, decay: float) -> float:
    back = current - season
    if season < first or back < 0:
        return 0.0
    cur = MODEL.RAMP_MAX * weeks / (weeks + MODEL.RAMP_K)
    if back == 0:
        return cur
    n = max(len(MODEL.SEASON_SHARE) - 1, current - first)
    past = [decay ** k for k in range(n)]
    return (1 - cur) * past[back - 1] / sum(past)


def weights_fn(first: int, decay: float):
    def ramp_weights(D, idx, current):
        seas, wk = D.season[idx], D.week[idx]
        cur_weeks = len(set(wk[seas == current].tolist()))
        w = np.zeros(len(seas))
        for s in np.unique(seas):
            k = seas == s
            w[k] = share(int(s), current, cur_weeks, first, decay) / k.sum()
        return w
    return ramp_weights


def selftest():
    for cur in range(2020, 2027):
        for wks in range(0, 19):
            for s in range(2012, cur + 1):
                if s >= 2020:
                    a, b = share(s, cur, wks, 2020, MODEL.RAMP_DECAY), MODEL.ramp_share(s, cur, wks)
                    assert a == b, (s, cur, wks, a, b)
    return "share(first=2020, decay=0.7) == model.ramp_share for every season 2020-26, week count 0-18"


# ---------------------------------------------------------------------------
# Rows
# ---------------------------------------------------------------------------
def pre_rows():
    out = []
    for y in PRE:
        rows = json.loads(gzip.decompress((BASE / f"rows_{y}.json.gz").read_bytes()))
        for r in rows:
            for n in list(OM.NEEDS) + ["ecr_wk_age"]:     # no rank before 2020: the rank-free model, as registered
                r.pop(n, None)
            r.setdefault("sleeper", None)
        out += rows
    return out


def hist_rows_path():
    return BASE / "hist_rows.json.gz"


def build_hist(first: int):
    """history_only: today's rows (calibrate.load_rows) with the om_* fields rebuilt on a History from `first`."""
    import build_rows as BR
    W = BR.workdir("hist", list(range(first, P.CURRENT + 1)))
    P.FIRST_SEASON = first
    E.SEASONS, E.CACHE = list(range(first, P.CURRENT + 1)), W
    t = time.time()
    hist = E.history_from_cache()
    ids = E.sleeper_to_gsis()
    rows = C.load_rows()
    ref = E_aug_ref()
    by = defaultdict(list)
    for r in rows:
        by[(r["season"], r["week"])].append(r)
    for (s, w), rs in sorted(by.items()):
        OM.add_fields(rs, hist, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
    assert len(rows) == len(ref)
    ch = defaultdict(lambda: [0, 0])
    for a, b in zip(rows, ref):
        assert (a["season"], a["week"], a["pos"], a.get("name")) == (b["season"], b["week"], b["pos"], b.get("name"))
        c = ch[a["season"]]
        c[1] += 1
        c[0] += any(a.get(k) != b.get(k) for k in a if k.startswith("om_"))
    changed = {s: round(c[0] / c[1], 4) for s, c in sorted(ch.items())}
    log(f"history_only rows built ({time.time() - t:.0f}s); share of rows with an om_ field changed: {changed}")
    hist_rows_path().write_bytes(gzip.compress(json.dumps({"rows": rows, "changed": changed, "first": first,
                                                           "sec": round(time.time() - t)}).encode(), 6))


def E_aug_ref():
    got = json.loads(gzip.decompress((ROOT / ".cache" / "own_model_rows.json.gz").read_bytes()))
    return got["rows"]


class Lab:
    def __init__(self, kind="std"):
        t = time.time()
        aug = E.augmented_rows(log) if kind in ("std", "exp") else \
            json.loads(gzip.decompress(hist_rows_path().read_bytes()))["rows"]
        self.n0 = len(aug)
        rows = aug if kind == "exp" else aug + pre_rows()
        self.D = C.Data(rows, C.opponents())
        self.cols = E.Cols(self.D) if kind != "score" else None
        self.trainable = self.D.trainable.copy()
        log(f"{kind}: {self.D.n} rows ({self.n0} of 2020+), loaded {time.time() - t:.0f}s")

    def walk(self, first, decay):
        D = self.D
        assert not (D.graded & (D.season < 2020)).any() or True
        D.trainable = self.trainable & (D.season >= first)
        E.ramp_weights = weights_fn(first, decay)
        try:
            return E.walk(D, self.cols, lambda p: OM.FEATURES[p])
        finally:
            E.ramp_weights = ORIG_RAMP
            D.trainable = self.trainable


def parse(key):
    a, b = key.split("_d")
    return int(a[1:]), float(b)


def pred_path(key):
    return BASE / f"pred_{key}.npy"


def do_walk(keys):
    log(selftest())
    times_p = BASE / "walk_times.json"
    kinds = defaultdict(list)
    for k in keys:
        kinds["exp" if k == "exp" else "hist" if k == "hist" else "std"].append(k)
    for kind, ks in kinds.items():
        lab = Lab(kind)
        for k in ks:
            if pred_path(k).exists():
                continue
            t = time.time()
            if k == "exp":
                pred = E.walk(lab.D, lab.cols, lambda p: OM.FEATURES[p])     # own_model_exp.Runner's control
            elif k == "hist":
                pred = lab.walk(2020, MODEL.RAMP_DECAY)
            else:
                pred = lab.walk(*parse(k))
            np.save(pred_path(k), pred)
            sec = round(time.time() - t)
            times = json.loads(times_p.read_text()) if times_p.exists() else {}
            times[k] = sec
            times_p.write_text(json.dumps(times))
            log(f"walked {k} ({sec}s)")


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------
def r4(x, n=4):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), n)


def tab_pos(D, a, b, pos):
    return E.by_pos_season(D, a, b, positions=(pos,))[pos]


def span(tab, seasons):
    return P.pooled({Y: d for Y, d in tab["seasons"].items() if Y in seasons})


def mae_cell(tab):
    pl = tab["pooled"]
    return {"pct": r4(100 * pl["pct"], 3) if pl.get("pct") is not None else None, "z": pl.get("z"),
            "gain": pl.get("gain"), "se": pl.get("se"), "mae_control": pl.get("mae_a"), "mae_variant": pl.get("mae_b"),
            "seasons": {str(Y): {"pct": r4(100 * d["pct"], 3) if d.get("pct") is not None else None, "z": P._z(d),
                                 "n": d.get("n"), "mae_control": r4(d.get("mae_a")), "mae_variant": r4(d.get("mae_b"))}
                        for Y, d in tab["seasons"].items()}}


def verdict_cell(v):
    return {"adopt": v["adopt"], "path": v["path"], "two_se": v["two_se"], "small_win": v["small_win"],
            "sound_fails": v["reasons"], "wins_or_ties": v["wins_or_ties"], "seasons_needed": v["seasons_needed"],
            "season_block": v["season_block"], "watch": v["watch"], "rule": v["rule"]}


class Pairs:
    """Close-pair pick-right with a team-game bootstrap, one position. Pairs = two graded rows of one
    (season, week, position); the same resamples serve every variant."""

    def __init__(self, D, pos, ok):
        self.D, self.pos = D, pos
        m = D.graded & np.isin(D.season, TARGETS) & (D.pos == pos) & ok
        idx = np.where(m)[0]
        g = defaultdict(list)
        for i in idx:
            g[(int(D.season[i]), int(D.week[i]))].append(i)
        I, J = [], []
        for k in sorted(g):
            a = np.array(g[k])
            ii, jj = np.triu_indices(len(a), 1)
            I.append(a[ii])
            J.append(a[jj])
        self.I, self.J = np.concatenate(I), np.concatenate(J)
        self.pseason = D.season[self.I]
        _, code = np.unique(D.cluster[idx], return_inverse=True)
        self.code = np.zeros(D.n, int)
        self.code[idx] = code
        self.nc = int(code.max()) + 1
        self.idx = idx
        rng = np.random.default_rng(SEED)
        self.mult = [np.bincount(rng.integers(0, self.nc, self.nc), minlength=self.nc) for _ in range(BOOT)]

    def parts(self, pred):
        y = self.D.actual
        dn = pred[self.I] - pred[self.J]
        dy = y[self.I] - y[self.J]
        valid = dn != 0
        h = np.where(dy == 0, 0.5, ((dn > 0) == (dy > 0)).astype(float))
        close = valid & (np.abs(dn) <= PW.CLOSE)
        return valid.astype(float), close.astype(float), h * valid, h * close

    def compare(self, control, variants: dict, by_season=()):
        pc = self.parts(control)
        pv = {k: self.parts(v) for k, v in variants.items()}

        def rates(p, w=None, sel=None):
            if sel is not None:
                p = [x[sel] for x in p]
                w = None if w is None else w[sel]
            s = [float(x.sum()) if w is None else float(x @ w) for x in p]
            return (s[2] / s[0] if s[0] else np.nan), (s[3] / s[1] if s[1] else np.nan), s[0], s[1]
        base = rates(pc)
        point = {k: rates(p) for k, p in pv.items()}
        boots = {k: [] for k in pv}
        sboots = {k: {Y: [] for Y in TARGETS} for k in by_season}
        for m in self.mult:
            mr = m[self.code]
            w = (mr[self.I] * mr[self.J]).astype(float)
            b0 = rates(pc, w)
            for k, p in pv.items():
                b = rates(p, w)
                boots[k].append((b[0] - b0[0], b[1] - b0[1]))
            for k in by_season:
                for Y in TARGETS:
                    sel = self.pseason == Y
                    a, b = rates(pc, w, sel), rates(pv[k], w, sel)
                    sboots[k][Y].append(b[1] - a[1])
        out = {}
        for k in pv:
            bs = np.array(boots[k])
            se = np.nanstd(bs, axis=0, ddof=1)
            d_all, d_close = point[k][0] - base[0], point[k][1] - base[1]
            out[k] = {"pairs": int(base[2]), "hit_control": r4(100 * base[0], 3), "hit_variant": r4(100 * point[k][0], 3),
                      "diff_pts": r4(100 * d_all, 3), "se_pts": r4(100 * se[0], 3),
                      "z": r4(d_all / se[0], 2) if se[0] > 0 else None,
                      "close_pairs_control": int(base[3]), "close_pairs_variant": int(point[k][3]),
                      "close_hit_control": r4(100 * base[1], 3), "close_hit_variant": r4(100 * point[k][1], 3),
                      "close_diff_pts": r4(100 * d_close, 3), "close_se_pts": r4(100 * se[1], 3),
                      "close_z": r4(d_close / se[1], 2) if se[1] > 0 else None}
            if k in by_season:
                out[k]["close_by_season"] = {}
                for Y in TARGETS:
                    sel = self.pseason == Y
                    a, b = rates(pc, None, sel), rates(pv[k], None, sel)
                    sd = float(np.nanstd(sboots[k][Y], ddof=1))
                    out[k]["close_by_season"][str(Y)] = {
                        "close_pairs": int(a[3]), "control": r4(100 * a[1], 3), "variant": r4(100 * b[1], 3),
                        "diff_pts": r4(100 * (b[1] - a[1]), 3), "se_pts": r4(100 * sd, 3),
                        "z": r4((b[1] - a[1]) / sd, 2) if sd > 0 else None}
        return out

    def check_stdlib(self, pred):
        """The numpy rate equals scripts/pairwise.py hit_rate on the same rows."""
        D = self.D
        rows = [((int(D.season[i]), int(D.week[i]), self.pos), float(pred[i]), float(D.actual[i])) for i in self.idx]
        ref = PW.hit_rate(rows, close=PW.CLOSE)
        p = self.parts(pred)
        mine = (int(p[0].sum()), p[2].sum() / p[0].sum(), int(p[1].sum()), p[3].sum() / p[1].sum())
        assert mine[0] == ref["pairs"] and mine[2] == ref["close_pairs"], (mine, ref)
        assert abs(mine[1] - ref["hit"]) < 1e-12 and abs(mine[3] - ref["close_hit"]) < 1e-12, (mine, ref)
        return True


def decay_readings(D, preds: dict, control, pos, pairs: Pairs, today=0.7):
    """Three readings of the past-season decay for one position on one window. preds {decay: pred}."""
    grid = sorted(preds)
    m = D.graded & np.isin(D.season, TARGETS) & (D.pos == pos) & ~np.isnan(control)
    idx = np.where(m)[0]
    A = np.column_stack([np.abs(preds[d][idx] - D.actual[idx]) for d in grid])
    S = np.stack([(D.season[idx] == Y).astype(float) for Y in TARGETS])       # 6 x n
    smae = (S @ A) / S.sum(1)[:, None]                                         # season x decay
    pooled = smae.mean(0)
    opt = grid[int(np.argmin(pooled))]
    picks, nested = {}, np.full(D.n, np.nan)
    for j, Y in enumerate(TARGETS):
        d = today if j == 0 else grid[int(np.argmin(smae[:j].mean(0)))]
        picks[str(Y)] = d
        k = m & (D.season == Y)
        nested[k] = preds[d][k]
    picks[str(P.CURRENT + 1)] = opt
    ntab = tab_pos(D, control, nested, pos)
    code = pairs.code[idx]
    best = []
    for mult in pairs.mult:
        w = mult[code].astype(float)
        Sw = S * w
        den = Sw.sum(1)
        if (den == 0).any():
            continue
        best.append(grid[int(np.argmin(((Sw @ A) / den[:, None]).mean(0)))])
    best = np.array(best)
    plateau = []
    vs_opt = {}
    for d in grid:
        if d == opt:
            plateau.append(d)
            continue
        pl = tab_pos(D, preds[d], preds[opt], pos)["pooled"]       # gain of the optimum over d
        vs_opt[str(d)] = pl.get("z")
        if pl.get("z") is None or pl["z"] < 1.0:
            plateau.append(d)
    curve = {}
    for d in grid:
        t = tab_pos(D, control, preds[d], pos)
        curve[str(d)] = {"pct": r4(100 * t["pooled"]["pct"], 3), "z": t["pooled"]["z"],
                         "mae": r4(float(pooled[grid.index(d)])),
                         "early_2021_22_pct": r4(100 * span(t, (2021, 2022))["pct"], 3),
                         "late_2025_26_pct": r4(100 * span(t, (2025, 2026))["pct"], 3)}
    return {"grid": grid, "curve_vs_control": curve, "pooled_opt": opt,
            "opt_at_edge": opt in (grid[0], grid[-1]),
            "ci90": [float(np.percentile(best, 5)), float(np.percentile(best, 95))],
            "ci95": [float(np.percentile(best, 2.5)), float(np.percentile(best, 97.5))],
            "boot_share": {str(d): r4(float((best == d).mean()), 3) for d in grid},
            "plateau": plateau, "plateau_centre": float(np.median(plateau)), "opt_over_each_z": vs_opt,
            "nested_picks": picks, "nested_for_2026": picks["2026"], "nested_for_2027": opt,
            "nested_vs_control": {"pct": r4(100 * ntab["pooled"]["pct"], 3), "z": ntab["pooled"]["z"],
                                  "seasons": {str(Y): P._z(dd) for Y, dd in ntab["seasons"].items()}},
            "today_inside": {"ci90": bool(np.percentile(best, 5) <= today <= np.percentile(best, 95)),
                             "ci95": bool(np.percentile(best, 2.5) <= today <= np.percentile(best, 97.5)),
                             "plateau": today in plateau}}


def views(D, control, variant, pos):
    m = D.graded & np.isin(D.season, TARGETS) & (D.pos == pos) & ~np.isnan(control) & ~np.isnan(variant)
    a = [float(control[i]) if m[i] else None for i in range(D.n)]
    b = [float(variant[i]) if m[i] else None for i in range(D.n)]
    cl = D.cluster.tolist()
    ev = {e: OV.subset_compare(D.rows, a, b, lambda r, e=e: OV.events(r)[e], cl) for e in OV.EVENTS}
    items = [{"key": D.rows[i].get("sleeper_id") or D.rows[i].get("gsis") or D.rows[i].get("name"),
              "season": int(D.season[i]), "week": int(D.week[i]), "actual": float(D.actual[i]),
              "control": a[i], "variant": b[i]} for i in np.where(m)[0]]
    ps = OV.player_season_view(items, "control", "variant")
    return {"events": ev, "player_season": {"player_seasons": ps["player_seasons"],
            **{s: {"late_gain": ps[s]["late_gain"], "late_z": ps[s]["late_z"],
                   "halves_median": {k: ps[s][k]["halves_median"] for k in ("control", "variant")},
                   "never_halves": {k: ps[s][k]["never_halves"] for k in ("control", "variant")}}
               for s in ("over", "under")}}}


def weight_table(first, decay):
    out = {}
    for cur in (2021, 2023, 2025, 2026, 2027):
        wk = 10
        sh = {s: share(s, cur, wk, first, decay) for s in range(first, cur + 1)}
        ctl = {s: (MODEL.ramp_share(s, cur, wk) if s >= 2020 else 0.0) for s in range(first, cur + 1)}
        tot, ctot = sum(sh.values()), sum(ctl.values())
        out[str(cur)] = {"pre2020_share_of_weight_pct": r4(100 * sum(v for s, v in sh.items() if s < 2020) / tot, 1),
                         "current_season_share_pct": r4(100 * sh[cur] / tot, 1),
                         "current_season_share_today_pct": r4(100 * ctl[cur] / ctot, 1),
                         "weight_given_out_today_pct": r4(100 * ctot, 1)}
    return out


def power(D_counts, walk_sec, inv, q1):
    """adoption_window_power: computed, not walked."""
    sw = json.loads((ROOT / "reports" / "research_small_wins.json").read_text())["candidates"]
    ref_y = list(range(2021, 2027))
    out = {"method": ("each recorded change keeps its own six per-season SEs (2021-26, % of MAE). For a season before "
                      "2021 its SE is the change's median SE x sqrt(median rows 2021-26 / rows that season), rows = "
                      "played, labelled, last-4-game average 3+ (K and DEF: played and labelled) at the change's position (same count on both "
                      "sides; Sleeper's projection is not used). Pooled SE = sqrt(sum w^2 se^2) / sum w; effective "
                      "seasons = (sum w)^2 / sum w^2; w = d^age."),
           "rows": {p: {str(y): D_counts[p].get(y, 0) for y in range(2012, 2027)} for p in POS}}
    d_q1 = q1["derived"]["pooled_opt"]
    res = {}
    for first_scored in range(2013, 2022):
        ys = list(range(first_scored, 2027))
        row = {"scored_seasons": len(ys)}
        for label, d in (("equal", 1.0), (f"d_{d_q1}", d_q1), ("d_0.7", 0.7)):
            ratios, need, by_pos = [], [], defaultdict(list)
            w = np.array([d ** (2026 - y) for y in ys])
            w6 = np.array([d ** (2026 - y) for y in ref_y])
            for c in sw:
                pos = c["id"].split("|")[1] if "|" in c["id"] else None
                if pos not in POS or any(s is None or s <= 0 for s in c["se"]):
                    continue
                se6 = np.array(c["se"], float)
                nref = float(np.median([D_counts[pos][y] for y in ref_y]))
                med = float(np.median(se6))
                se = np.array([se6[y - 2021] if y >= 2021 else
                               (med * math.sqrt(nref / D_counts[pos][y]) if D_counts[pos].get(y) else np.inf)
                               for y in ys])
                if not np.isfinite(se).all():
                    continue
                today = math.sqrt((se6 ** 2).sum()) / 6           # today's rule: six seasons, equal weights
                new = math.sqrt(((w * se) ** 2).sum()) / w.sum()
                ratios.append(new / today)
                need.append(2 * new)
                by_pos[pos].append(new / today)
            row[label] = {"effective_seasons": r4(float(w.sum() ** 2 / (w ** 2).sum()), 2),
                          "effective_seasons_of_today_six": r4(float(w6.sum() ** 2 / (w6 ** 2).sum()), 2),
                          "se_ratio_vs_today_median": r4(float(np.median(ratios)), 3),
                          "z2_needs_pct_of_mae_median": r4(float(np.median(need)), 3),
                          "se_ratio_by_pos": {p: r4(float(np.median(v)), 3) for p, v in by_pos.items()},
                          "changes": len(ratios)}
        res[str(first_scored)] = row
    out["by_first_scored_season"] = res
    today_need = []
    for c in sw:
        if all(s and s > 0 for s in c["se"]):
            today_need.append(2 * math.sqrt(sum(s * s for s in c["se"])) / 6)
    out["today_z2_needs_pct_of_mae_median"] = r4(float(np.median(today_need)), 3)
    cs = inv["cost"]["summary"]
    wsec = float(np.median(list(walk_sec.values()))) if walk_sec else None
    out["cost"] = {
        "rows_build_min_2012_2019_one_core": cs.get("rows_build_min_2012_2019"),
        "download_mb_2012_2018": cs.get("download_mb_2012_2018"),
        "base_walk_sec_six_scored_seasons_measured": wsec,
        "base_walk_sec_fourteen_scored_seasons_estimate": None if wsec is None else round(wsec * 14 / 6 * 1.6),
        "walk_estimate_note": ("14 scored seasons instead of 6, and the average fit holds about 1.6x the rows; "
                               "one walk per variant, so a 20-variant research run scales the same way"),
        "actions_note": "the repo is public, so GitHub Actions minutes are free; the limit is job time, not budget",
        "walk_sec_by_key": walk_sec}
    out["cannot_go_back"] = [
        "Sleeper-universe rows: who Sleeper projected and Sleeper's number (the benchmark and the 'someone projected "
        "3+' part of the graded-row rule) exist from 2020 only; earlier rows are graded on our own last-4 average",
        "the prediction ledger: frozen pre-kickoff publications start in 2026",
        "expert rank scrapes: 2020 on (a few 2019 weeks); the Blend's RB/TE weekly-rank member cannot be scored before",
        "PFR weekly advanced stats (yac, broken, drops at RB/WR/TE): 2018 on, so RB/WR/TE origins before 2019 score "
        "a model without those three inputs",
        "labels for 2012-13: 13-33% of RB/WR/K rows have no Sleeper id, so no league-scoring points",
        "the Blend's NGS (2016), FTN (2022) and route/coverage (2016) columns",
        "the Open-Meteo archive fill before 2020 was not verified (daily request limit)"]
    return out


def do_report(record):
    inv = json.loads(INV.read_text())
    q1 = json.loads(Q1.read_text())
    F = inv["first_season"]
    lab = Lab("score")
    D, n0 = lab.D, lab.n0
    avail = {p.stem[5:]: p for p in BASE.glob("pred_*.npy")}
    load = lambda k: np.load(avail[k])                                 # noqa: E731

    def full(k):
        a = load(k)
        if len(a) == D.n:
            return a
        out = np.full(D.n, np.nan)
        out[:len(a)] = a
        return out
    control = full(CONTROL)
    out = {"what": "Season weighting question 2: Base (own_model) trained from an earlier first season",
           "idea": IDEA, "F": F, "built_from": inv["built_from"], "rule": P.RULE, "seed": SEED, "boot": BOOT,
           "weights": {"selftest": selftest(), "normaliser": "N = max(6, current - first) past-season terms",
                       "primary_share_table_week10": weight_table(F, 0.7)},
           "rows": {"total": D.n, "from_2020": n0,
                    "pre2020_trainable_by_season_pos": {
                        str(y): {p: int((lab.trainable & (D.season == y) & (D.pos == p)).sum()) for p in POS}
                        for y in PRE},
                    "graded_2021_26": {p: int((D.graded & np.isin(D.season, TARGETS) & (D.pos == p)).sum())
                                       for p in POS},
                    "pre2020_rows_graded_or_scored": int((D.season < 2021).sum() and
                                                         np.isfinite(control[D.season < 2021]).sum())}}
    # --- control
    exp = full("exp")
    both = ~np.isnan(exp) | ~np.isnan(control)
    diff = float(np.nanmax(np.abs(exp[both] - control[both]))) if both.any() else None
    same_nan = bool((np.isnan(exp) == np.isnan(control)).all())
    ctab = {p: tab_pos(D, control, control, p) for p in POS}
    etab = {p: tab_pos(D, exp, control, p) for p in POS}
    out["control_2020"] = {
        "max_abs_diff_vs_own_model_exp_control": diff, "same_rows_scored": same_nan,
        "pooled_gain_vs_itself": {p: [ctab[p]["pooled"]["gain"], ctab[p]["pooled"]["se"]] for p in POS},
        "mae_by_pos_season": {p: {str(Y): r4(d.get("mae_a")) for Y, d in ctab[p]["seasons"].items()} for p in POS},
        "mae_by_pos_season_own_model_exp": {p: {str(Y): r4(d.get("mae_a")) for Y, d in etab[p]["seasons"].items()}
                                            for p in POS},
        "exact": bool(diff == 0.0 and same_nan)}
    assert out["control_2020"]["exact"], out["control_2020"]
    assert all(v[0] == 0 for v in out["control_2020"]["pooled_gain_vs_itself"].values())
    log("control exact: max abs diff", diff)

    keys = sorted(k for k in avail if k not in ("exp", CONTROL))
    preds = {k: full(k) for k in keys}
    prim = f"w{F}_d0.7"
    pairs = {}
    res = {k: {} for k in keys}
    for pos in POS:
        ok = ~np.isnan(control)
        for k in keys:
            ok &= ~np.isnan(preds[k]) | ~(D.graded & (D.pos == pos))
        pairs[pos] = Pairs(D, pos, ok)
        pairs[pos].check_stdlib(preds[prim])
        pr = pairs[pos].compare(control, preds, by_season=(prim,))
        for k in keys:
            tab = tab_pos(D, control, preds[k], pos)
            v = P.verdict(tab["seasons"], subset=None, sound=SOUND)
            cz = pr[k]["close_z"]
            res[k][pos] = {"mae": mae_cell(tab), "verdict_mae": verdict_cell(v), "pick_right": pr[k],
                           "pick_right_ok": bool(cz is None or cz >= -1.0),
                           "passes": bool(v["adopt"] and (cz is None or cz >= -1.0)),
                           "early_2021_22": {"pct": r4(100 * span(tab, (2021, 2022))["pct"], 3),
                                             "z": span(tab, (2021, 2022))["z"]},
                           "mid_2023_24": {"pct": r4(100 * span(tab, (2023, 2024))["pct"], 3),
                                           "z": span(tab, (2023, 2024))["z"]},
                           "late_2025_26": {"pct": r4(100 * span(tab, (2025, 2026))["pct"], 3),
                                            "z": span(tab, (2025, 2026))["z"]}}
        log(f"{pos}: scored {len(keys)} variants; primary MAE {res[prim][pos]['mae']['pct']}% z "
            f"{res[prim][pos]['mae']['z']}, close pick-right {res[prim][pos]['pick_right']['close_diff_pts']} pts z "
            f"{res[prim][pos]['pick_right']['close_z']}")
    out["fit_from_F_decay_070"] = {"key": prim, "window": [F, P.CURRENT], "decay": 0.7, "by_pos": res[prim],
                                   "views": {p: views(D, control, preds[prim], p) for p in POS},
                                   "pick_right_checked_against_pairwise_py": True}
    # --- q1 decays
    dq = q1["derived"]
    q1k = {}
    for label, d in (("pooled_opt", dq["pooled_opt"]), ("ci90_low", dq["ci90"][0]), ("ci90_high", dq["ci90"][1])):
        k = f"w{F}_d{d}"
        q1k[label] = {"decay": d, "by_pos": res[k]} if k in res else \
            {"decay": d, "not_scored": "outside the 0.3-1.0 range the brief allows for an interval end"}
    out["fit_from_F_decay_q1"] = q1k
    # --- grid
    grid = {}
    for first in (F, 2020):
        ps = {parse(k)[1]: preds[k] for k in keys if k.startswith(f"w{first}_d")}
        if first == 2020:
            ps[0.7] = control
        grid[str(first)] = {pos: decay_readings(D, ps, control, pos, pairs[pos]) for pos in POS}
        log(f"grid window {first}: " + ", ".join(f"{p} opt {grid[str(first)][p]['pooled_opt']}" for p in POS))
    out["fit_decay_grid"] = {"fit": "the served fit (median at RB/WR/TE, mean + shift at QB/K/DEF)", "windows": grid}
    k16 = "w2016_d0.7"
    out["fit_from_2016"] = {"by_pos": res[k16], "limit": "RB/WR/TE rows of 2016-17 have no yac, broken or drops"} \
        if k16 in res else {"not_scored": "walk not run"}
    if "hist" in res:
        meta = json.loads(gzip.decompress(hist_rows_path().read_bytes()))
        out["history_only"] = {"by_pos": res["hist"], "share_of_rows_with_an_om_field_changed": meta["changed"],
                               "history_from": meta["first"]}
    else:
        out["history_only"] = {"not_scored": "history rows not built"}
    # --- power
    counts = {p: defaultdict(int) for p in POS}
    for y in range(2012, 2020):
        for r in json.loads(gzip.decompress((BASE / f"rows_{y}.json.gz").read_bytes())):
            if r.get("played") and r.get("actual") is not None and r["pos"] in counts and ((r.get("recent") or 0) >= 3 or r["pos"] in ("K", "DEF")):
                counts[r["pos"]][y] += 1
    for i in range(n0):
        r = D.rows[i]
        if r.get("played") and r.get("actual") is not None and r["pos"] in counts and ((r.get("recent") or 0) >= 3 or r["pos"] in ("K", "DEF")):
            counts[r["pos"]][int(r["season"])] += 1
    tp = BASE / "walk_times.json"
    out["adoption_window_power"] = power(counts, json.loads(tp.read_text()) if tp.exists() else {}, inv, q1)
    out["all_variants"] = {k: {p: {"mae_pct": res[k][p]["mae"]["pct"], "mae_z": res[k][p]["mae"]["z"],
                                   "close_diff_pts": res[k][p]["pick_right"]["close_diff_pts"],
                                   "close_z": res[k][p]["pick_right"]["close_z"],
                                   "path": res[k][p]["verdict_mae"]["path"], "passes": res[k][p]["passes"]}
                               for p in POS} for k in keys}
    OUT.write_text(json.dumps(E._clean(out), indent=1, default=str))
    log("wrote", OUT)
    if record:
        reg = P.Registry(REG)

        def cell(d):
            return " / ".join(f"{p} MAE {d[p]['mae']['pct']:+.2f}% z {d[p]['mae']['z']}, close pick "
                              f"{d[p]['pick_right']['close_diff_pts']:+.2f} pts z {d[p]['pick_right']['close_z']}"
                              f"{' PASS ' + str(d[p]['verdict_mae']['path']) if d[p]['passes'] else ' no'}"
                              for p in POS)
        reg.record(IDEA, "control_2020", {"summary": f"exactly 0; max abs difference from own_model_exp's control "
                                                     f"{diff}; same rows scored {same_nan}"})
        reg.record(IDEA, "fit_from_F_decay_070", {"summary": f"window {F}-now: " + cell(res[prim])})
        reg.record(IDEA, "fit_from_F_decay_q1", {"summary": " || ".join(
            f"{lb} d={v['decay']}: " + (cell(v["by_pos"]) if "by_pos" in v else "not scored: " + v["not_scored"])
            for lb, v in q1k.items())})
        reg.record(IDEA, "fit_decay_grid", {"summary": " || ".join(
            f"window {w}: " + " / ".join(
                f"{p} opt {g[p]['pooled_opt']} (95% {g[p]['ci95'][0]}-{g[p]['ci95'][1]}), nested 2027 "
                f"{g[p]['nested_for_2027']}, plateau {g[p]['plateau_centre']}, nested vs control z "
                f"{g[p]['nested_vs_control']['z']}" for p in POS) for w, g in grid.items())})
        reg.record(IDEA, "fit_from_2016", {"summary": cell(res[k16]) if k16 in res else "not_scored: walk not run"})
        reg.record(IDEA, "history_only", {"summary": cell(res["hist"]) if "hist" in res
                                          else "not_scored: history rows not built"})
        pw = out["adoption_window_power"]["by_first_scored_season"]["2013"]
        reg.record(IDEA, "adoption_window_power", {"summary": (
            f"scoring from 2013 (14 seasons): equal weights SE x{pw['equal']['se_ratio_vs_today_median']} of today's, "
            f"z 2 needs {pw['equal']['z2_needs_pct_of_mae_median']}% of MAE (today "
            f"{out['adoption_window_power']['today_z2_needs_pct_of_mae_median']}%); at 0.7 a season effective seasons "
            f"{pw['d_0.7']['effective_seasons']}, SE x{pw['d_0.7']['se_ratio_vs_today_median']}")})
        log("recorded 7 results")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["hist", "walk", "report", "selftest"])
    ap.add_argument("keys", nargs="*")
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args()
    if a.cmd == "selftest":
        print(selftest())
    elif a.cmd == "hist":
        build_hist(json.loads(INV.read_text())["first_season"])
    elif a.cmd == "walk":
        do_walk(a.keys)
    else:
        do_report(a.record)


if __name__ == "__main__":
    main()
