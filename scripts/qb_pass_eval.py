"""Offline evaluation of the QB passing projection (numpy; not a runtime module).

    python scripts/qb_pass_eval.py diagnose   # gap to Sleeper by component and slice
    python scripts/qb_pass_eval.py improve    # candidate changes, select 2025, confirm 2026
    python scripts/qb_pass_eval.py            # both; writes reports/qb_passing.json

Rows: every QB row of the decision matrix that played with a projection of 3+
(qb_proj_eval.graded), 2021-2025 Weeks 2-18 and 2026 Weeks 2-10. On each row:

  ours     qb_proj component stats (calibrated, backup share applied), walk-forward
  own      the live QB design "own" (matrix.Models, ridge + median offsets), fitted
           on every earlier week
  sleeper  Sleeper's projected stat line, scored with the league's settings
  actual   Sleeper's stat line for the game (= the matrix's actual points)

Components are scored in league points so they add up to the total:
pass_yd, pass_td (+ 40/50-yard TD bonuses), int (+ pick-six), sack, cmp40,
b400 (400-yard bonus), rush (yards, TDs, 40+ runs, long rush TDs), misc
(fumbles, 2-pt). "Swap" attributions put Sleeper's component into our total
(and ours into Sleeper's) and score the change in MAE, paired and clustered by
team-game (stats.paired_diff).
"""
from __future__ import annotations

import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import qb_context_eval as QE  # noqa: E402
import qb_proj as QP  # noqa: E402
import qb_proj_eval as QPE  # noqa: E402
from sources import FIRST_SEASON, ROOT  # noqa: E402

CURRENT = 2026
SEASONS = range(FIRST_SEASON + 1, CURRENT + 1)
WEEKS = {s: range(2, 19) for s in SEASONS}
WEEKS[CURRENT] = range(2, 11)
OUT = ROOT / "reports" / "qb_passing.json"

COMP = {
    "pass_yd": ("pass_yd",),
    "pass_td": ("pass_td", "pass_td_40p", "pass_td_50p"),
    "int": ("pass_int", "pass_int_td"),
    "sack": ("pass_sack",),
    "cmp40": ("pass_cmp_40p",),
    "b400": ("bonus_pass_yd_400",),
    "rush": ("rush_yd", "rush_td", "rush_40p", "rush_td_40p", "rush_td_50p", "rush_2pt"),
    "misc": ("fum_lost", "pass_2pt", "fum_rec", "fum_rec_td"),
}
RAW_STATS = ("pass_att", "pass_cmp", "pass_yd", "pass_td", "pass_int", "pass_sack", "rush_att", "rush_yd", "rush_td")


def comp_points(stats: dict, sc: dict) -> dict:
    out = {c: sum(stats.get(k, 0.0) * sc.get(k, 0.0) for k in ks) for c, ks in COMP.items()}
    out["total"] = sum(v * sc[k] for k, v in stats.items() if k in sc and isinstance(v, (int, float)))
    return out


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------
def attach_ours(pj, ctx, rows, sc):
    for r in rows:
        p = pj.project(r["gsis"], r["team"], r["season"], r["week"])
        r["_ours"] = p
        r["qb_own"] = p["pts"] if p else r.get("recent")
        for k, v in QP.component_points(p, r.get("recent")).items():
            r[k] = v
        st = ctx.expected_starter(r["team"], r["season"], r["week"])[0]
        r["_starter"] = st == r["gsis"]


def own_walk_forward(rows_by_season, season, weeks, design="own", key="_own"):
    """The live matrix design, walk-forward: fit on every earlier QB row (all seasons
    from FIRST_SEASON, every row that played), predict the week."""
    import matrix as M
    _, helped = M.load_selection()
    past = [r for y in range(FIRST_SEASON, season) for r in _all_rows(y)]
    cur = _all_rows(season)
    for w in weeks:
        models = M.Models(past + [r for r in cur if r["week"] < w], season, helped)
        for r in rows_by_season[season]:
            if r["week"] == w:
                r[key] = models.predict(r, design)[0]


_ALL: dict = {}


def _all_rows(s):
    """Every QB matrix row of a season (training rows: backups included)."""
    if s not in _ALL:
        _ALL[s] = QPE.qb_rows(s, range(2, 19))
    return _ALL[s]


# ---------------------------------------------------------------------------
# Diagnosis
# ---------------------------------------------------------------------------
def gain(a, b, cl):
    return QE.gain(a, b, cl)


def _fmt(g):
    return f"{g['gain']:+.3f}±{g['se']:.3f} ({g['pct']:+.1f}%)" if g.get("se") is not None else f"{g['gain']:+.3f}"


def component_table(rows, sc):
    """Per component: mean projected/actual points, bias, MAE, corr for ours and Sleeper,
    and the swap attributions."""
    rs = [r for r in rows if r.get("_ours") and r.get("_sl_stats") and r.get("_act_stats")]
    cl = [r["_cl"] for r in rs]
    ours = [comp_points(r["_ours"]["stats"], sc) for r in rs]
    sl = [comp_points(r["_sl_stats"], sc) for r in rs]
    act = [comp_points(r["_act_stats"], sc) for r in rs]
    tot_o = np.array([o["total"] for o in ours]); tot_s = np.array([s["total"] for s in sl])
    tot_a = np.array([a["total"] for a in act])
    out = {"n": len(rs), "mae_ours": round(float(np.mean(np.abs(tot_o - tot_a))), 3),
           "mae_sleeper": round(float(np.mean(np.abs(tot_s - tot_a))), 3), "components": {}}
    for c in COMP:
        o = np.array([x[c] for x in ours]); s = np.array([x[c] for x in sl]); a = np.array([x[c] for x in act])
        swap_in = tot_o - o + s      # ours with Sleeper's component
        swap_out = tot_s - s + o     # Sleeper's with ours
        out["components"][c] = {
            "mean_ours": round(float(o.mean()), 3), "mean_sleeper": round(float(s.mean()), 3),
            "mean_actual": round(float(a.mean()), 3),
            "mae_ours": round(float(np.mean(np.abs(o - a))), 3), "mae_sleeper": round(float(np.mean(np.abs(s - a))), 3),
            "corr_ours": round(float(np.corrcoef(o, a)[0, 1]), 3) if o.std() > 0 and a.std() > 0 else None,
            "corr_sleeper": round(float(np.corrcoef(s, a)[0, 1]), 3) if s.std() > 0 and a.std() > 0 else None,
            "ours_with_sleepers": gain(tot_o - tot_a, swap_in - tot_a, cl),
            "sleeper_with_ours": gain(tot_s - tot_a, swap_out - tot_a, cl),
        }
    for k in RAW_STATS:
        o = np.array([r["_ours"]["stats"].get(k, 0.0) if k != "pass_cmp" else 0.0 for r in rs])
        s = np.array([r["_sl_stats"].get(k, 0.0) for r in rs]); a = np.array([r["_act_stats"].get(k, 0.0) for r in rs])
        if k == "pass_cmp":
            continue
        out.setdefault("stats", {})[k] = {
            "mean_ours": round(float(o.mean()), 2), "mean_sleeper": round(float(s.mean()), 2),
            "mean_actual": round(float(a.mean()), 2),
            "mae_ours": round(float(np.mean(np.abs(o - a))), 3), "mae_sleeper": round(float(np.mean(np.abs(s - a))), 3),
            "corr_ours": round(float(np.corrcoef(o, a)[0, 1]), 3), "corr_sleeper": round(float(np.corrcoef(s, a)[0, 1]), 3)}
    return out


def slices(rows, pred_key="_own"):
    """Gap (own vs Sleeper, + = Sleeper better) by slice, with excess over the share of rows."""
    rs = [r for r in rows if r.get(pred_key) is not None and r.get("sleeper") is not None]
    e_o = np.array([r[pred_key] - r["actual"] for r in rs]); e_s = np.array([r["sleeper"] - r["actual"] for r in rs])
    cl = [r["_cl"] for r in rs]
    d = np.abs(e_o) - np.abs(e_s)
    tot = QE.gain(e_s, e_o, cl)
    defs = {
        "expected starter": lambda r: r["_starter"],
        "not expected starter": lambda r: not r["_starter"],
        "mobile (rush >= 25% of his pts)": lambda r: r.get("_mobile") is True,
        "pocket": lambda r: r.get("_mobile") is False,
        "under 8 prior games (2 seasons)": lambda r: (r["_ours"] or {}).get("games", 0) < 8,
        "rookie season": lambda r: r.get("_rookie"),
        "new team this season": lambda r: r.get("_new_team"),
        "sleeper proj 25+": lambda r: r["sleeper"] >= 25,
        "sleeper proj 20-25": lambda r: 20 <= r["sleeper"] < 25,
        "sleeper proj 15-20": lambda r: 15 <= r["sleeper"] < 20,
        "sleeper proj < 15": lambda r: r["sleeper"] < 15,
        "fav 7+": lambda r: (r.get("spread") or 0) >= 7,
        "dog 7+": lambda r: (r.get("spread") or 0) <= -7,
        "total 48+": lambda r: (r.get("total") or 0) >= 4,
        "total < 42": lambda r: (r.get("total") or 0) < -2,
        "weeks 2-4": lambda r: r["week"] <= 4,
        "weeks 5-10": lambda r: 5 <= r["week"] <= 10,
        "weeks 11-18": lambda r: r["week"] >= 11,
        "wind 15+": lambda r: (r.get("wind") or 0) >= 15,
        "status listed": lambda r: bool(r.get("status")),
    }
    out = {"n": len(rs), "gap": tot}
    for lab, fn in defs.items():
        m = np.array([bool(fn(r)) for r in rs])
        if m.sum() < 15:
            continue
        sub = QE.gain(e_s[m], e_o[m], [c for c, k in zip(cl, m) if k])
        # excess: contribution to the mean gap beyond its share (d * (m - share)), mean over rows
        share = m.mean()
        ex = QE.gain(np.zeros(len(rs)), (d * (m - share)), cl)   # paired vs 0 gives mean |x|: use direct below
        exc = d * m - share * d
        from stats import cluster_mean
        cm = cluster_mean(list(map(float, exc)), cl)
        out[lab] = {"n": int(m.sum()), "share": round(float(share), 3), "gap": sub,
                    "bias_own": round(float(-e_o[m].mean()), 2), "bias_sleeper": round(float(-e_s[m].mean()), 2),
                    "excess": round(cm["mean"], 4), "excess_se": None if cm["se"] is None else round(cm["se"], 4)}
        del ex
    return out


def tag_rows(rows_by_season, pj):
    """Mobile, rookie and new-team flags from history before the week."""
    for s, rs in rows_by_season.items():
        for r in rs:
            q = r["gsis"]
            games = [x for x in pj.qb.get(q, []) if x[0] < r["season"] or x[0] == r["season"] and x[1] < r["week"]]
            r["_rookie"] = not any(x[0] < r["season"] for x in games)
            last_prev = [x for x in games if x[0] < r["season"]]
            r["_new_team"] = bool(last_prev) and last_prev[-1][2] != r["team"]
            st = (r.get("_ours") or {}).get("stats") or {}
            pts = (r.get("_ours") or {}).get("parts") or {}
            rush = sum(v for k, v in pts.items() if k.startswith("rush"))
            tot = sum(pts.values()) or 0.0
            r["_mobile"] = (rush / tot >= 0.25) if tot > 3 else None
            del st


def diagnose(rows_by_season, sc):
    out = {}
    for lab, seasons in (("2021-2025", range(2021, 2026)), ("2025", (2025,)), ("2026", (2026,))):
        rs = [r for s in seasons for r in rows_by_season[s]]
        cl = [r["_cl"] for r in rs]
        e_s = [r["sleeper"] - r["actual"] for r in rs]
        res = {"n": len(rs), "sleeper_mae": round(float(np.mean(np.abs(e_s))), 3)}
        for k, name in (("qb_own", "raw qb_own"), ("_own", "own design"), ("recent", "last-4")):
            e = [(r.get(k) if r.get(k) is not None else r["recent"]) - r["actual"] for r in rs]
            g = QE.gain(e_s, e, cl)
            g["mae"] = round(float(np.mean(np.abs(e))), 3)
            res[name] = g
        st = [r for r in rs if r["_starter"]]
        if st:
            res["starters"] = {"n": len(st), **{name: QE.gain([r["sleeper"] - r["actual"] for r in st],
                                                              [r[k] - r["actual"] for r in st], [r["_cl"] for r in st])
                                                for k, name in (("qb_own", "raw qb_own"), ("_own", "own design"))}}
        res["components_all"] = component_table(rs, sc)
        res["components_starters"] = component_table(st, sc)
        res["slices"] = slices(rs)
        res["calibration"] = calibration(rs)
        out[lab] = res
    return out


def calibration(rows):
    """Actual - projected by projection bin, for ours (own design) and Sleeper."""
    out = {}
    for key, name in (("_own", "own"), ("sleeper", "sleeper"), ("qb_own", "qb_own")):
        bins = defaultdict(list)
        for r in rows:
            v = r.get(key)
            if v is None:
                continue
            b = "<12" if v < 12 else "12-16" if v < 16 else "16-20" if v < 20 else "20-24" if v < 24 else "24+"
            bins[b].append(r["actual"] - v)
        out[name] = {b: {"n": len(v), "mean": round(float(np.mean(v)), 2), "median": round(float(np.median(v)), 2),
                         "se": round(float(np.std(v) / math.sqrt(len(v))), 2)}
                     for b, v in sorted(bins.items())}
    return out


# ---------------------------------------------------------------------------
def prepare():
    """Rows by season (graded rows are the same objects as the training rows), the
    projector, context and scoring. qb_own is (re)computed on every row."""
    from actuals import week_projections, week_stats
    f = QE.readonly_fetcher()
    cfg = json.loads((ROOT / "config.json").read_text())
    league = f.sleeper(f"/league/{cfg['league_id']}")
    sc = league["scoring_settings"]
    ctx, pj = QPE.build(f, league)
    rows = {}
    for s in range(FIRST_SEASON, CURRENT + 1):
        allr = _all_rows(s)
        for r in allr:
            r["_cl"] = QE.cluster(r)
        if s in SEASONS:
            for w in WEEKS[s]:
                proj, act = week_projections(f, s, w), week_stats(f, s, w)
                for r in allr:
                    if r["week"] == w:
                        r["_sl_stats"] = proj.get(r.get("sleeper_id"), {})
                        r["_act_stats"] = act.get(r.get("sleeper_id"), {})
            rows[s] = [r for r in QPE.graded(allr) if r["week"] in WEEKS[s]]
    refresh(pj, ctx, sc)
    return rows, pj, ctx, sc


def refresh(pj, ctx, sc):
    """Clear the projector's caches (settings changed) and recompute qb_own on every row."""
    pj._cal.clear(); pj._prior.clear(); pj._vol.clear()
    pj.__dict__.pop("_calproj", None)
    for s in range(FIRST_SEASON, CURRENT + 1):
        attach_ours(pj, ctx, _all_rows(s), sc)


def run_diagnosis(rows, pj, sc):
    tag_rows(rows, pj)
    for s in SEASONS:
        own_walk_forward(rows, s, WEEKS[s])
    return diagnose(rows, sc)


# ---------------------------------------------------------------------------
# Improvements: each variant against the current settings on identical rows
# ---------------------------------------------------------------------------
BASE = {k: getattr(QP, k) for k in ("QB_GAMES", "DEF_GAMES", "K_ATT", "K_DEF", "DEF_EXP", "TD_IMPLIED_EXP",
                                     "TEAM_GAMES", "YDS_IMPLIED_EXP", "K_RATE", "HALF_LIFE", "B400_SD", "EPA_EFF",
                                     "DRIFT_K", "DRIFT_STATS", "FAV_TERM", "BACKUP_STAT")}
VARIANTS = {
    "yards x implied^0.5": {"YDS_IMPLIED_EXP": 0.5},
    "yards x implied^1": {"YDS_IMPLIED_EXP": 1.0},
    "TD x implied^1.5": {"TD_IMPLIED_EXP": 1.5},
    "TD x implied^0.75": {"TD_IMPLIED_EXP": 0.75},
    "shrink TD/INT 600": {"K_RATE": {"td": 600, "int": 600}},
    "shrink TD/INT 1200": {"K_RATE": {"td": 1200, "int": 1200}},
    "shrink yds/sack 150": {"K_RATE": {"yds": 150, "sack": 150, "cmp40": 150}},
    "recency half-life 8": {"HALF_LIFE": 8},
    "recency half-life 16": {"HALF_LIFE": 16},
    "EPA efficiency 1.0": {"EPA_EFF": 1.0},
    "EPA efficiency 2.0": {"EPA_EFF": 2.0},
    "400 bonus sd 0.2x+20": {"B400_SD": (0.2, 20.0)},
    "400 bonus sd 0.15x+15": {"B400_SD": (0.15, 15.0)},
    "season drift K=16": {"DRIFT_K": 16.0},
    "season drift K=48": {"DRIFT_K": 48.0},
    "season drift K=96": {"DRIFT_K": 96.0},
    "season drift K=48 yards only": {"DRIFT_K": 48.0, "DRIFT_STATS": ("pass_yd",)},
    "opponent 5 games": {"DEF_GAMES": 5},
    "opponent 12 games": {"DEF_GAMES": 12},
    "opponent shrink 200": {"K_DEF": 200},
    "opponent shrink 800": {"K_DEF": 800},
    "team volume 4 games": {"TEAM_GAMES": 4},
    "team volume 10 games": {"TEAM_GAMES": 10},
    "big-favourite volume term": {"FAV_TERM": True},
    # The settings tuned on 2025 alone before (reports/qb_proj.md), re-tested rolling-origin
    "shrink 150": {"K_ATT": 150},
    "shrink 600": {"K_ATT": 600},
    "his games 8": {"QB_GAMES": 8},
    "his games 24": {"QB_GAMES": 24},
    "opponent exponent 0.25": {"DEF_EXP": 0.25},
    "opponent exponent 0.75": {"DEF_EXP": 0.75},
}
# Grids: for each season Y, the member (or the current setting) with the lowest error on the
# seasons before Y is used for Y: selection never sees the season it is scored on.
FAMILIES = {
    "yards x implied": ("yards x implied^0.5", "yards x implied^1"),
    "TD x implied": ("TD x implied^1.5", "TD x implied^0.75"),
    "TD/INT shrink": ("shrink TD/INT 600", "shrink TD/INT 1200"),
    "recency": ("recency half-life 8", "recency half-life 16"),
    "EPA efficiency": ("EPA efficiency 1.0", "EPA efficiency 2.0"),
    "400 bonus sd": ("400 bonus sd 0.2x+20", "400 bonus sd 0.15x+15"),
    "season drift": ("season drift K=16", "season drift K=48", "season drift K=96", "season drift K=48 yards only"),
    "opponent window": ("opponent 5 games", "opponent 12 games", "opponent shrink 200", "opponent shrink 800"),
    "team volume window": ("team volume 4 games", "team volume 10 games"),
    "shrink": ("shrink 150", "shrink 600"),
    "his games": ("his games 8", "his games 24"),
    "opponent exponent": ("opponent exponent 0.25", "opponent exponent 0.75"),
}


def rolling_select(base, members: dict) -> tuple[dict, dict]:
    """Errors where each season uses the candidate (current settings included) with the lowest
    MAE over the earlier evaluated seasons; the first season uses the current settings."""
    out, chosen = {}, {}
    for kind in base:
        out[kind] = {}
        for s in EVAL:
            prior = [y for y in EVAL if y < s]
            best, best_mae = "current", None
            if prior:
                for lab, errs in [("current", base)] + list(members.items()):
                    m = float(np.mean(np.abs(np.concatenate([errs[kind][y] for y in prior]))))
                    if best_mae is None or m < best_mae - 1e-9:
                        best, best_mae = lab, m
            out[kind][s] = (base if best == "current" else members[best])[kind][s]
            chosen[f"{kind} {s}"] = best
    return out, chosen


# The settings before this study (backup share as a sum ratio). The improve grid, the designs
# and the backup tests are all scored against these, as recorded in reports/qb_passing.md.
PREVIOUS = {"BACKUP_STAT": "mean"}


def set_settings(cfg):
    for k, v in {**BASE, **cfg}.items():
        setattr(QP, k, v)


EVAL = tuple(SEASONS)          # rolling origin: every season 2021-2026 predicted walk-forward


def errors(rows, key):
    return {s: [(r.get(key) if r.get(key) is not None else r["recent"]) - r["actual"] for r in rows[s]]
            for s in EVAL}


def score_variant(rows, pj, ctx, sc, cfg, designs=None):
    """Raw qb_own and the own design (walk-forward) errors on every season under cfg."""
    set_settings(cfg)
    refresh(pj, ctx, sc)
    out = {"raw": errors(rows, "qb_own")}
    for s in EVAL:
        own_walk_forward(rows, s, WEEKS[s])
    out["own"] = errors(rows, "_own")
    for name, names in (designs or {}).items():
        for s in EVAL:
            design_walk_forward(rows, s, WEEKS[s], names, key="_d")
        out[name] = errors(rows, "_d")
    return out


def _pair(rows, a, b, seasons, starters=False):
    ea, eb, cl = [], [], []
    for s in seasons:
        for i, r in enumerate(rows[s]):
            if starters and not r["_starter"]:
                continue
            ea.append(a[s][i]); eb.append(b[s][i]); cl.append(r["_cl"])
    g = QE.gain(ea, eb, cl)
    g["mae"] = round(float(np.mean(np.abs(eb))), 4)
    g["mae_ref"] = round(float(np.mean(np.abs(ea))), 4)
    return g


def verdict(res, kind):
    """The adoption rule: pooled 2021-2026 gain > 2 SE and >= 0.5% of error, a win or a tie
    within 1 SE in at least 4 of the 6 seasons, and not worse on 2026."""
    pooled = res[f"{kind} pooled"]
    per = [res[f"{kind} {s}"] for s in EVAL]
    ok_seasons = sum(1 for g in per if g["se"] is not None and g["gain"] >= -g["se"])
    last = res[f"{kind} {EVAL[-1]}"]
    passes = bool(pooled["z"] is not None and pooled["z"] > 2 and pooled["pct"] >= 0.5
                  and ok_seasons >= 4 and last["gain"] >= 0)
    return {"passes": passes, "seasons_ok": ok_seasons, "pooled_z": pooled["z"], "pooled_pct": pooled["pct"]}


def compare(rows, base, var):
    res = {}
    for kind in var:
        if kind not in base:
            continue
        for s in EVAL:
            g = _pair(rows, base[kind], var[kind], (s,))
            gs = _pair(rows, base[kind], var[kind], (s,), starters=True)
            g["starters"] = {k: gs[k] for k in ("gain", "se", "pct")}
            res[f"{kind} {s}"] = g
        g = _pair(rows, base[kind], var[kind], EVAL)
        gs = _pair(rows, base[kind], var[kind], EVAL, starters=True)
        g["starters"] = {k: gs[k] for k in ("gain", "se", "pct")}
        res[f"{kind} pooled"] = g
        res[f"{kind} verdict"] = verdict(res, kind)
    return res


def vs_sleeper(rows, errs):
    sl = {s: [r["sleeper"] - r["actual"] for r in rows[s]] for s in EVAL}
    out = {}
    for kind, by in errs.items():
        for lab, ss in [(str(s), (s,)) for s in EVAL] + [("pooled", EVAL)]:
            g = _pair(rows, sl, by, ss)
            g["sleeper_mae"] = g.pop("mae_ref")
            gs = _pair(rows, sl, by, ss, starters=True)
            g["starters"] = {k: gs[k] for k in ("n", "gain", "se", "pct")}
            out[f"{kind} {lab}"] = g
    return out


def design_walk_forward(rows_by_season, season, weeks, names, key="_d", starters_only=False):
    """A QB ridge on `names` with the own design's median offsets (matrix.fit + Models.offsets),
    walk-forward. names may include component factors set by attach_ours. starters_only: fit
    (and the offsets) on expected starters' rows only (qb_start = 1)."""
    import matrix as M
    past = [r for y in range(FIRST_SEASON, season) for r in _all_rows(y)]
    cur = _all_rows(season)
    for w in weeks:
        train = past + [r for r in cur if r["week"] < w]
        if starters_only:
            train = [r for r in train if r.get("qb_start", 1.0) == 1.0]
        models = M.Models(train, season)
        m = M.fit(train, ("QB",), season, names)
        offs = models.offsets(("custom", tuple(names)), m, ("QB",)) if m else {}
        for r in rows_by_season[season]:
            if r["week"] != w:
                continue
            if not m:
                r[key] = None
                continue
            v, _ = models._raw(m, r)
            r[key] = max(v + offs.get((r["pos"], M.calib_bin(v)), 0.0), 0.0)


def improve(rows, pj, ctx, sc, only=None):
    base = score_variant(rows, pj, ctx, sc, PREVIOUS)
    rep = {"baseline_vs_sleeper": vs_sleeper(rows, base), "variants": {}}
    print_vs(rep["baseline_vs_sleeper"], "baseline")
    allv = {}
    for lab, cfg in VARIANTS.items():
        if only and lab not in only:
            continue
        t0 = time.time()
        var = score_variant(rows, pj, ctx, sc, {**PREVIOUS, **cfg})
        allv[lab] = var
        rep["variants"][lab] = {"settings": {k: list(v) if isinstance(v, tuple) else v for k, v in cfg.items()},
                                **compare(rows, base, var)}
        print_cmp(lab, rep["variants"][lab], time.time() - t0)
    rep["families"] = {}
    print("== grids, chosen rolling-origin on earlier seasons")
    for fam, labs in FAMILIES.items():
        mem = {k: allv[k] for k in labs if k in allv}
        if not mem:
            continue
        sel, chosen = rolling_select(base, mem)
        rep["families"][fam] = {"chosen": chosen, **compare(rows, base, sel)}
        print_cmp(fam + " (rolling)", rep["families"][fam])
    set_settings({})
    return rep, base, allv


def print_vs(res, lab):
    print(f"== {lab} vs Sleeper")
    for k, g in res.items():
        print(f"  {k:14s} mae {g['mae']:.3f} (Sleeper {g['sleeper_mae']:.3f}) {_fmt(g)}"
              f"  starters {g['starters']['gain']:+.3f}±{g['starters']['se']:.3f} ({g['starters']['pct']:+.1f}%)")


def print_cmp(lab, res, secs=0.0):
    for kind in ("raw", "own"):
        if f"{kind} pooled" not in res:
            continue
        per = " ".join(f"{str(s)[2:]}:{res[f'{kind} {s}']['pct']:+.1f}" for s in EVAL)
        g, v = res[f"{kind} pooled"], res[f"{kind} verdict"]
        print(f"  {lab[:34]:34s} {kind:4s} pooled {g['gain']:+.3f}±{g['se']:.3f} ({g['pct']:+.2f}%) [{per}]"
              f" ok {v['seasons_ok']}/6{' PASS' if v['passes'] else ''}", flush=True)


DESIGN_SETS = {
    "lean: qb_own + qb_start": ["qb_own", "qb_start"],
    "lean + li, spread, total": ["qb_own", "qb_start", "li", "spread", "total"],
    "own with components (no qb_own)": None,          # filled in designs()
    "own + components": None,
    "components + qb_start": list(QP.COMPONENTS) + ["qb_start"],
    "components + qb_start + recent": list(QP.COMPONENTS) + ["qb_start", "recent"],
}


def designs(rows, pj, ctx, sc, cfg=None):
    """QB matrix designs on our projection, each against the live "own" design on identical rows."""
    import matrix as M
    _, helped = M.load_selection()
    own = list(M.spec("own", "QB", helped)[2])
    sets = dict(DESIGN_SETS)
    sets["own with components (no qb_own)"] = [n for n in own if n != "qb_own"] + list(QP.COMPONENTS)
    sets["own + components"] = own + list(QP.COMPONENTS)
    errs = score_variant(rows, pj, ctx, sc, {**PREVIOUS, **(cfg or {})}, designs=sets)
    rep = {"own_factors": own, "vs_sleeper": vs_sleeper(rows, errs), "vs_own": {}}
    print_vs(rep["vs_sleeper"], f"designs {cfg or 'current settings'}")
    for name in sets:
        res = compare(rows, {"own": errs["own"]}, {"own": errs[name]})
        rep["vs_own"][name] = res
        print_cmp(name + " vs own", res)
    return rep


COMBO = {"YDS_IMPLIED_EXP": 1.0, "TD_IMPLIED_EXP": 1.5, "TEAM_GAMES": 10, "FAV_TERM": True}


def override_backups(rows, errs_own, key="qb_own"):
    """The own design for expected starters, our projection as is (`key`) for everyone else."""
    return {s: [(r[key] - r["actual"]) if not r["_starter"] else e for r, e in zip(rows[s], errs_own[s])]
            for s in EVAL}


def extra(rows, pj, ctx, sc):
    """Backups (the median share; own design for starters only) and the combined passing settings."""
    base = score_variant(rows, pj, ctx, sc, PREVIOUS)
    out = {}
    tests = {}
    tests["backup override (mean share)"] = {"own": override_backups(rows, base["own"])}
    med = score_variant(rows, pj, ctx, sc, {"BACKUP_STAT": "median"})
    tests["backup share median"] = med
    tests["backup median + override"] = {"own": override_backups(rows, med["own"])}
    combo = score_variant(rows, pj, ctx, sc, {**PREVIOUS, **COMBO})
    tests["passing combo"] = combo
    cm = score_variant(rows, pj, ctx, sc, {**COMBO, "BACKUP_STAT": "median"})
    tests["passing combo + backup median"] = cm
    tests["passing combo + backup median + override"] = {"own": override_backups(rows, cm["own"])}
    for lab, var in tests.items():
        out[lab] = compare(rows, base, var)
        print_cmp(lab, out[lab])
    out["vs_sleeper"] = {lab: vs_sleeper(rows, {"own": var["own"]}) for lab, var in tests.items()}
    for lab, v in out["vs_sleeper"].items():
        print_vs({k: g for k, g in v.items() if k.endswith(("pooled", "2025", "2026"))}, lab)
    set_settings({})
    return out


def extra2(rows, pj, ctx, sc):
    """With the median backup share and backups on qb_own: the own design fitted on expected
    starters only, a lean design, and the passing combo, each against median + override."""
    import matrix as M
    _, helped = M.load_selection()
    own = list(M.spec("own", "QB", helped)[2])
    lean = ["qb_own", "li", "spread", "total"]

    def run(cfg, names=None, starters_only=False):
        v = score_variant(rows, pj, ctx, sc, cfg)
        if names is None:
            return override_backups(rows, v["own"])
        for y in EVAL:
            design_walk_forward(rows, y, WEEKS[y], names, key="_d", starters_only=starters_only)
        return override_backups(rows, errors(rows, "_d"))

    med = {"BACKUP_STAT": "median"}
    ref = {"own": run(med)}
    tests = {
        "own fitted on starters only": {"own": run(med, own, True)},
        "own fitted on starters only + passing combo": {"own": run({**med, **COMBO}, own, True)},
        "lean (qb_own, li, spread, total) on starters": {"own": run(med, lean, True)},
        "own + passing combo": {"own": run({**med, **COMBO})},
    }
    out = {}
    for lab, var in tests.items():
        out[lab] = compare(rows, ref, var)
        print_cmp(lab + " vs median+override", out[lab])
    out["vs_sleeper"] = {lab: vs_sleeper(rows, var) for lab, var in tests.items()}
    for lab, v in out["vs_sleeper"].items():
        print_vs({k: g for k, g in v.items() if k.endswith(("pooled", "2025", "2026"))}, lab)
    set_settings({})
    return out


def save(key, value):
    """Merge one section into reports/qb_passing.json (re-read first: modes run in parallel)."""
    prev = json.loads(OUT.read_text()) if OUT.exists() else {}
    prev[key] = value
    OUT.write_text(json.dumps(prev, indent=1, default=str))


def main():
    t0 = time.time()
    rows, pj, ctx, sc = prepare()
    print(f"loaded {sum(map(len, rows.values()))} graded rows in {time.time() - t0:.0f}s", flush=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode in ("diagnose", "all"):
        set_settings(PREVIOUS)   # the gap as it was before this study
        refresh(pj, ctx, sc)
        rep = run_diagnosis(rows, pj, sc)
        set_settings({})
        save("diagnosis", rep)
        show(rep)
    if mode in ("designs", "all"):
        save("designs", designs(rows, pj, ctx, sc))
    if mode in ("extra2", "all"):
        save("extra2", extra2(rows, pj, ctx, sc))
    if mode in ("extra", "all"):
        save("extra", extra(rows, pj, ctx, sc))
    if mode in ("improve", "all"):
        rep, _, _ = improve(rows, pj, ctx, sc, only=sys.argv[2:] if mode == "improve" and len(sys.argv) > 2 else None)
        save("improve", rep)


def show(rep):
    for lab, res in rep.items():
        print(f"\n===== {lab}: n {res['n']}, Sleeper MAE {res['sleeper_mae']}")
        for k in ("raw qb_own", "own design", "last-4"):
            print(f"  {k:12s} mae {res[k]['mae']:.3f} vs Sleeper {_fmt(res[k])}")
        if "starters" in res:
            print(f"  starters n {res['starters']['n']}: " + ", ".join(f"{k} {_fmt(v)}" for k, v in res["starters"].items() if k != "n"))
        for nm in ("components_all", "components_starters"):
            ct = res[nm]
            print(f"  -- {nm}: n {ct['n']}, MAE ours(raw comps) {ct['mae_ours']} sleeper {ct['mae_sleeper']}")
            for c, v in ct["components"].items():
                print(f"    {c:8s} mean o/s/a {v['mean_ours']:6.2f} {v['mean_sleeper']:6.2f} {v['mean_actual']:6.2f}"
                      f"  mae o/s {v['mae_ours']:.2f}/{v['mae_sleeper']:.2f}  r o/s {v['corr_ours']}/{v['corr_sleeper']}"
                      f"  ours+SL's {_fmt(v['ours_with_sleepers'])}  SL+ours {_fmt(v['sleeper_with_ours'])}")
            for k, v in ct.get("stats", {}).items():
                print(f"    {k:10s} mean o/s/a {v['mean_ours']:7.2f} {v['mean_sleeper']:7.2f} {v['mean_actual']:7.2f}"
                      f"  mae o/s {v['mae_ours']:.2f}/{v['mae_sleeper']:.2f}  r o/s {v['corr_ours']}/{v['corr_sleeper']}")
        print("  -- slices (gap = own vs Sleeper, - = own worse)")
        for k, v in res["slices"].items():
            if isinstance(v, dict) and "share" in v:
                print(f"    {k:32s} n {v['n']:4d} gap {_fmt(v['gap'])} excess {v['excess']:+.3f}±{v['excess_se']}"
                      f" bias own/sl {v['bias_own']:+.2f}/{v['bias_sleeper']:+.2f}")
        print("  -- calibration (actual - projected)", json.dumps(res["calibration"]))


if __name__ == "__main__":
    main()
