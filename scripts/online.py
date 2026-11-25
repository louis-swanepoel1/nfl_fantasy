"""Learning a little every week: soft challenger weights (stdlib only).

The owner wants the model to react within a season rather than wait for a
season-long, all-or-nothing promotion. This module gives every challenger a
weight that GROWS WITH ITS EVIDENCE instead of a 0/1 switch:

    value = champion + sum_c alpha_c * (challenger_c - champion)

alpha is the posterior mean of a Bayesian regression of the champion's
out-of-sample residual on the challenger's difference, with a prior centred
on 0 ("the challenger adds nothing") worth N0 player-weeks:

    r_i     = actual_i - champion_i                (graded, walk-forward rows)
    d_i     = challenger_i - champion_i
    alpha   = sum(rho^age d r) / (sum(rho^age d^2) + N0 * mean(d^2))
    alpha   clipped to [0, 1]

Every input is a published or walk-forward prediction for a week that is
already graded, scored against the points actually scored, so alpha uses
only weeks before the one it is applied to. With no evidence alpha is 0 (the
champion as is). A week's evidence fades by RHO per week (and the off-season
counts as OFFSEASON_WEEKS weeks), so the weight reacts within a season. N0,
RHO and CARRY are chosen per position rolling-origin on earlier seasons only
(scripts/arch_eval.py, reports/architecture.json).

Several challengers of one position are blended jointly (`joint_alphas`):
the same regression with one column per challenger, non-negative weights
whose sum is at most 1 (a convex blend of champion and challengers).

`hedge_alpha` is the alternative tested: an exponentially weighted forecaster
(Hedge) over a grid of blend weights, prior mass on 0.

Records are challengers.walk's format: {"week", "pos", "actual", "champion",
"pred": {cid: value}} plus an optional "season".
"""
from __future__ import annotations

import json
import math
from pathlib import Path

OFFSEASON_WEEKS = 4        # week 17 -> next season's week 2 counts as 5 steps of forgetting
ALPHA_MAX = 1.0
GRID = [i / 10 for i in range(11)]
DEFAULT = {"n0": 1000.0, "rho": 1.0, "carry": True}   # used when a position has no tuned setting
STATE = Path(__file__).resolve().parent.parent / "reports" / "architecture.json"


def ordinal(season: int, week: int) -> int:
    """Week counter across seasons: the off-season counts as OFFSEASON_WEEKS weeks."""
    return season * (17 + OFFSEASON_WEEKS) + week


# ---------------------------------------------------------------------------
# Sufficient statistics, one entry per graded week
# ---------------------------------------------------------------------------
def week_stats(records: list[dict], cids: list[str], season: int | None = None) -> dict:
    """{(season, week): {"A": k x k sum d d', "b": sum d r, "n": rows, "loss": [sum |r - a d|
    for a in GRID] per challenger}} over records where every cid has a prediction."""
    out = {}
    for r in records:
        preds = r.get("pred") or {}
        if any(preds.get(c) is None for c in cids) or r.get("actual") is None or r.get("champion") is None:
            continue
        key = (int(r.get("season", season or 0)), int(r["week"]))
        k = len(cids)
        e = out.setdefault(key, {"A": [[0.0] * k for _ in range(k)], "b": [0.0] * k, "n": 0,
                                 "loss": [[0.0] * len(GRID) for _ in range(k)]})
        res = r["actual"] - r["champion"]
        d = [preds[c] - r["champion"] for c in cids]
        for i in range(k):
            e["b"][i] += d[i] * res
            for j in range(k):
                e["A"][i][j] += d[i] * d[j]
            for g, a in enumerate(GRID):
                e["loss"][i][g] += abs(res - a * d[i])
        e["n"] += 1
    return out


def _discounted(stats: dict, target: tuple, rho: float, carry: bool):
    """Sums of the weeks strictly before `target`, each faded by rho^(age-1)."""
    k = None
    A = b = loss = None
    n = 0.0
    t = ordinal(*target)
    for key, e in stats.items():
        if key >= target:            # never a week at or after the one being predicted
            continue
        if not carry and key[0] != target[0]:
            continue
        w = rho ** (t - ordinal(*key) - 1)
        if k is None:
            k = len(e["b"])
            A = [[0.0] * k for _ in range(k)]
            b = [0.0] * k
            loss = [[0.0] * len(GRID) for _ in range(k)]
        for i in range(k):
            b[i] += w * e["b"][i]
            for j in range(k):
                A[i][j] += w * e["A"][i][j]
            for g in range(len(GRID)):
                loss[i][g] += w * e["loss"][i][g]
        n += w * e["n"]
    return A, b, loss, n


def _solve(A: list[list[float]], b: list[float]) -> list[float] | None:
    n = len(b)
    a = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(a[r][c]))
        if abs(a[p][c]) < 1e-12:
            return None
        a[c], a[p] = a[p], a[c]
        for r in range(n):
            if r != c:
                f = a[r][c] / a[c][c]
                a[r] = [x - f * y for x, y in zip(a[r], a[c])]
    return [a[i][n] / a[i][i] for i in range(n)]


def joint_alphas(stats: dict, target: tuple, n0: float, rho: float = 1.0, carry: bool = True) -> list[float]:
    """Posterior-mean blend weights for the challengers in `stats` (all zero without evidence).
    Ridge toward 0 with a prior worth n0 rows, then non-negative (active set) and sum <= 1."""
    A, b, _, n = _discounted(stats, target, rho, carry)
    if A is None or n <= 0:
        return [0.0] * (len(next(iter(stats.values()))["b"]) if stats else 0)
    k = len(b)
    active = [i for i in range(k) if A[i][i] > 1e-12]    # a challenger identical to the champion gets 0
    alpha = [0.0] * k
    while active:
        sub = [[A[i][j] + (n0 * A[i][i] / n if i == j else 0.0) for j in active] for i in active]
        sol = _solve(sub, [b[i] for i in active])
        if sol is None:
            break
        if all(x >= 0 for x in sol):
            for i, x in zip(active, sol):
                alpha[i] = x
            break
        active = [i for i, x in zip(active, sol) if x > 0]
    alpha = [min(max(x, 0.0), ALPHA_MAX) for x in alpha]
    s = sum(alpha)
    if s > 1.0:
        alpha = [x / s for x in alpha]
    return alpha


def soft_alpha(stats: dict, target: tuple, n0: float, rho: float = 1.0, carry: bool = True) -> float:
    """One challenger: alpha = sum d r / (sum d^2 (1 + n0 / n)), clipped to [0, 1]."""
    return joint_alphas(stats, target, n0, rho, carry)[0] if stats else 0.0


def hedge_alpha(stats: dict, target: tuple, eta: float, prior0: float = 0.5, rho: float = 1.0,
                carry: bool = True) -> float:
    """Exponentially weighted forecaster over GRID (blend weights 0..1), prior0 of the
    prior mass on 0 (the champion). Mean weight of the posterior over the grid."""
    _, _, loss, n = _discounted(stats, target, rho, carry)
    if loss is None or n <= 0:
        return 0.0
    L = loss[0]
    lo = min(L)
    prior = [prior0] + [(1 - prior0) / (len(GRID) - 1)] * (len(GRID) - 1)
    w = [p * math.exp(-eta * (x - lo)) for p, x in zip(prior, L)]
    tot = sum(w)
    return sum(a * x for a, x in zip(GRID, w)) / tot if tot else 0.0


# ---------------------------------------------------------------------------
# Applying them
# ---------------------------------------------------------------------------
def blend(champion: float | None, preds: dict, alphas: dict) -> float | None:
    """champion + sum alpha_c (pred_c - champion); a challenger with no prediction is skipped."""
    if champion is None:
        return None
    v = champion
    for c, a in (alphas or {}).items():
        if a and preds.get(c) is not None:
            v += a * (preds[c] - champion)
    return max(v, 0.0)


def settings(pos: str, state: dict | None = None) -> dict:
    """Tuned N0 / RHO / CARRY for a position (reports/architecture.json "online"), else DEFAULT."""
    if state is None:
        try:
            state = json.loads(STATE.read_text())
        except (OSError, ValueError):
            state = {}
    s = ((state.get("online") or {}).get("settings") or {}).get(pos) or {}
    return {**DEFAULT, **{k: s[k] for k in ("n0", "rho", "carry") if k in s}}


def weekly_alphas(records: list[dict], season: int, week: int, cids_by_pos: dict,
                  state: dict | None = None) -> dict:
    """{pos: {cid: alpha}} for `week` from graded records of earlier weeks (challengers.walk's
    output for this season, plus earlier seasons' records if they carry "season")."""
    out = {}
    for pos, cids in cids_by_pos.items():
        if not cids:
            continue
        st = settings(pos, state)
        recs = [r for r in records if r.get("pos") == pos]
        stats = week_stats(recs, list(cids), season)
        al = joint_alphas(stats, (season, week), st["n0"], st["rho"], st["carry"]) if stats else [0.0] * len(cids)
        out[pos] = {c: round(a, 4) for c, a in zip(cids, al)}
    return out


# ---------------------------------------------------------------------------
# Small trees (stdlib evaluation of offline-fitted boosted trees)
# ---------------------------------------------------------------------------
def eval_trees(model: dict, x: dict) -> float:
    """Sum of tree outputs for factor dict `x`. model = {"features": [...], "init": c,
    "lr": eta, "trees": [[node, ...]]}, node = {"f": i, "t": threshold, "l": i, "r": i} or {"v": leaf}."""
    feats = model["features"]
    v = model.get("init", 0.0)
    for tree in model["trees"]:
        i = 0
        while "v" not in tree[i]:
            node = tree[i]
            xv = x.get(feats[node["f"]])
            xv = 0.0 if xv is None else float(xv)
            i = node["l"] if xv <= node["t"] else node["r"]
        v += model.get("lr", 1.0) * tree[i]["v"]
    return v
