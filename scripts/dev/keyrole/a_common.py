"""Key role, group A: the shared scorer (research only; numpy). One shape for every family:

    loss[v]  one number per row at grid value v (lower is better): |number - actual| (F1), -excess hits (F2)
    season, cluster  per row (cluster = team-game, or the event)

nested(): each test season scored at the grid value best on protocol.selection_seasons (seasons equal, ties to the
value nearer today's; no earlier scored season -> today's); the 2027 value is the pick on every scored season.
Today's value is the control: its path scores exactly 0 by construction (the same array minus itself), asserted.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as P  # noqa: E402

REG = ROOT / "reports" / "registry" / "key_role_20261228.jsonl"
OUT = ROOT / ".cache" / "research" / "keyrole"
GRID = json.loads((Path(__file__).parent / "grid_A.json").read_text())
SEASONS = tuple(range(2021, 2027))
BOOT, SEED = 500, 20261228


def paired(la, lb, cl):
    """Gain of b over a (+ = b better) on identical rows, SE clustered."""
    la, lb = np.asarray(la, float), np.asarray(lb, float)
    n = len(la)
    if not n:
        return {"n": 0}
    d = la - lb
    mean = float(d.mean())
    _, inv = np.unique(np.asarray(cl), return_inverse=True)
    g = int(inv.max()) + 1
    s = np.bincount(inv, d - mean, g)
    se = float(np.sqrt(g / (g - 1) * (s ** 2).sum()) / n) if g > 1 else None
    z = None if not se else round(mean / se, 2)
    ma = float(la.mean())
    return {"n": n, "mae_a": round(ma, 4), "mae_b": round(float(lb.mean()), 4), "gain": round(mean, 5),
            "se": None if se is None else round(se, 5), "z": z if se else (0.0 if mean == 0 else None),
            "pct": round(mean / ma, 5) if ma else None}


def season_means(loss, season, seasons):
    return {v: {Y: float(L[season == Y].mean()) for Y in seasons if (season == Y).any()} for v, L in loss.items()}


def pick(means, sel, today, grid):
    """Best grid value on the seasons `sel` (seasons equal), ties to the value nearer today's."""
    sel = [Y for Y in sel if all(Y in means[v] for v in grid)]
    if not sel:
        return today
    sc = {v: sum(means[v][Y] for Y in sel) / len(sel) for v in grid}
    best = min(sc.values())
    return min((v for v in grid if sc[v] <= best + 1e-12), key=lambda v: (abs(v - today), v))


def nested(loss, season, cluster, today, grid=None, seasons=SEASONS, moved=None, sound="a measured cut", extra=None):
    """The registered primary on one cell. moved[v]: bool per row, the rows value v moves (targeted rows)."""
    grid = sorted(grid or loss)
    season, cluster = np.asarray(season), np.asarray(cluster)
    have = sorted(set(int(s) for s in np.unique(season)))
    means = season_means(loss, season, have)
    picks = {Y: pick(means, P.selection_seasons(Y, have), today, grid) for Y in seasons if Y in have}
    v27 = pick(means, [Y for Y in seasons if Y in have], today, grid)
    path = np.array(loss[today], float).copy()
    tgt = np.zeros(len(path), bool)
    for Y, v in picks.items():
        m = season == Y
        path[m] = loss[v][m]
        if moved is not None and v != today:
            tgt[m] = moved[v][m]
    ctl = np.asarray(loss[today], float)
    assert paired(ctl, ctl, cluster)["gain"] == 0.0            # the control scores exactly 0
    per = {Y: paired(ctl[season == Y], path[season == Y], cluster[season == Y]) for Y in picks}
    sub = paired(ctl[tgt], path[tgt], cluster[tgt]) if tgt.any() else {"n": 0}
    use = np.isin(season, list(picks))
    pooled_rows = paired(ctl[use], path[use], cluster[use])
    ver = P.verdict(per, subset=sub if sub.get("n") else None, sound=sound, seasons=tuple(picks))
    # the curve: each value against today's, pooled (seasons equal) and per season
    curve = {}
    for v in grid:
        ps = {Y: paired(ctl[season == Y], loss[v][season == Y], cluster[season == Y]) for Y in picks}
        curve[v] = {"pooled": P.pooled(ps), "seasons": {Y: (d.get("pct"), d.get("z")) for Y, d in ps.items()}}
    # pooled optimum with a cluster bootstrap, and the plateau centre
    rng = np.random.default_rng(SEED)
    _, inv = np.unique(cluster[use], return_inverse=True)
    g = int(inv.max()) + 1
    cnt = np.bincount(inv, minlength=g).astype(float)
    sums = np.stack([np.bincount(inv, np.asarray(loss[v], float)[use], g) for v in grid])
    opt = grid[int(np.argmin(sums.sum(1)))]
    draws = []
    for _ in range(BOOT):
        w = np.bincount(rng.integers(0, g, g), minlength=g)
        draws.append(grid[int(np.argmin((sums * w).sum(1) / max(1.0, (cnt * w).sum())))])
    best = paired(ctl[use], np.asarray(loss[opt], float)[use], cluster[use])
    plat = [v for v in grid if (paired(np.asarray(loss[v], float)[use], np.asarray(loss[opt], float)[use], cluster[use]).get("z") or 0) <= 1.0]
    out = {"today": today, "grid": grid, "picks": picks, "value_2027": v27, "per_season": per, "pooled": ver.get("pooled"),
           "pooled_rows": pooled_rows, "targeted": sub, "verdict": ver.get("verdict"), "adopt": ver.get("adopt"),
           "path": ver.get("path"), "guard": ver.get("guard"), "season_block": ver.get("season_block"),
           "reasons": ver.get("reasons"), "pooled_optimum": opt,
           "optimum_interval_90": [float(np.quantile(draws, 0.05)), float(np.quantile(draws, 0.95))],
           "optimum_gain": best, "plateau": plat, "plateau_centre": float(np.median(plat)) if plat else None,
           "curve": {str(v): {"pct": c["pooled"].get("pct"), "z": c["pooled"].get("z"), "gain": c["pooled"].get("gain")} for v, c in curve.items()},
           "curve_seasons": {str(v): c["seasons"] for v, c in curve.items()}, "edge_pick": v27 in (grid[0], grid[-1]) and v27 != today}
    if extra:
        out.update(extra(picks, path))
    return out


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def record(idea, variant, result, register_spec=None):
    reg = P.Registry(REG)
    if reg.entry(idea, variant) is None:
        reg.register(idea, variant, register_spec or "diagnostic", primary=False)
    reg.record(idea, variant, clean(result))


def save(name, obj):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(clean(obj), indent=1, sort_keys=True))
