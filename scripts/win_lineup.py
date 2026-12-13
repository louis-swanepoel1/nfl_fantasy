"""The lineup that maximises the chance to win the week (standard library only).

The lineup rule (lineup.py) starts the players with the highest median. This week's result is two
win points, the head-to-head game and the median game (league_average_match), so the lineup that
wins most often is the one that maximises

    P(my total > opponent's total) + P(my total > the league median)

and a favourite can prefer the steadier player while an underdog wants the one who can blow up.
This module answers that question for one team, on the matchup simulation's own player
distributions and same-game correlations (sim.py), with common random numbers so every candidate
lineup is compared on the same simulated weeks.

    d = player_draws(rows, params, n=4000, seed=11)      # every player in the week, once
    res = choose(slots, pool, value, d, opp_total, thr)  # {"ids", "gain", "base_ids", ...}

Candidates are the median lineup plus every one- and two-player swap of sound players (no listing,
expected to play) within slot eligibility; a pick that adds less than MIN_GAIN expected win points
keeps the median lineup, so the page doesn't flip-flop on simulation noise.
Measured in reports/win_lineup.md (scripts/research_win_lineup.py).
"""
from __future__ import annotations

import random
from collections import defaultdict
from itertools import combinations

import lineup as LU
import sim

MIN_GAIN = 0.01      # expected win points (both games together) a pick must add over the median lineup
MAX_LOSS = 5.0       # candidates more than this many median points below the median lineup are skipped
SOUND_P = sim.EXPECTED_P   # a swap may only involve players at least this likely to play


def player_draws(rows: list[dict], params: dict, n: int, seed: int) -> dict:
    """{id: {"pts": [healthy points] * n, "u": [uniform] * n, "pp": chance he takes the field}}.

    rows: sim inputs {id, pos, team, opp, proj (points if he plays), p_play}; a player listed twice
    is drawn once. Players in the same NFL game move together through the simulation's Gaussian
    copula (sim.pair_key, params["corr"]); games are independent. Whether he plays is a separate
    uniform, so the same draw serves his own manager (raw chance) and other teams' lineups
    (masked(..., factor)), and every lineup reads the same weeks."""
    corr = params.get("corr", {})
    var, seen = [], set()
    for r in rows:
        if r.get("id") in seen or r.get("proj") is None:
            continue
        m = sim._marginal(r.get("pos"), params)
        if m is None:
            continue
        seen.add(r["id"])
        var.append({**r, "table": sim._table(m.healthy(r["proj"])),
                    "pp": sim.play_prob(r.get("p_play"), m.dnp(r["proj"]))})
    blocks = defaultdict(list)
    for i, p in enumerate(var):
        g = tuple(sorted(x for x in (p.get("team"), p.get("opp")) if x)) or ("?", i)
        blocks[g].append(i)
    rnd = random.Random(seed)
    hi, inv = sim.ZN - 1, 1 / sim.ZSTEP
    out = {}
    for g in sorted(blocks, key=str):
        idx = blocks[g]
        c = [[1.0 if a == b else corr.get(sim.pair_key(var[a], var[b]) or "", 0.0) for b in idx] for a in idx]
        L = sim.cholesky(c) or sim.cholesky(sim.nearest_psd(c))
        eps = [[rnd.gauss(0.0, 1.0) for _ in range(n)] for _ in idx]
        for a, i in enumerate(idx):
            z = [L[a][0] * x for x in eps[0]]
            for b in range(1, a + 1):
                if L[a][b]:
                    lab = L[a][b]
                    z = [x + lab * y for x, y in zip(z, eps[b])]
            tab = var[i]["table"]
            out[var[i]["id"]] = {"pts": [tab[min(hi, max(0, int((x + sim.ZMAX) * inv + 0.5)))] for x in z],
                                 "u": [rnd.random() for _ in range(n)], "pp": var[i]["pp"]}
    return out


def masked(d: dict, factor: float = 1.0) -> list[float]:
    """A player's simulated points with his zeros. factor < 1: only that share of his would-be
    zeros reach the lineup (sim's lineup_dnp_factor, for a lineup another manager sets)."""
    pp = 1.0 - (1.0 - d["pp"]) * factor
    return [x if u < pp else 0.0 for x, u in zip(d["pts"], d["u"])]


def team_total(ids, draws: dict, factor: float = 1.0, n: int | None = None) -> list[float]:
    """A lineup's simulated totals (players without a draw count 0)."""
    vecs = [masked(draws[i], factor) for i in ids if i in draws]
    if not vecs:
        return [0.0] * (n or 0)
    return [sum(xs) for xs in zip(*vecs)]


def median_bar(others: list[list[float]]) -> list[float] | None:
    """Per simulated week, the total I must beat to beat the league median: with k teams (me
    included) and the other k - 1 totals sorted, that is the ((k - 1) // 2)-th of them."""
    if len(others) < 3:
        return None
    k = len(others) + 1
    j = (k - 1) // 2
    return [sorted(col)[j] for col in zip(*others)]


def win_points(total: list[float], opp: list[float] | None, bar: list[float] | None) -> tuple[float, float]:
    """(P(beat the opponent), P(beat the median)); a tie with the opponent is half a win."""
    n = len(total) or 1
    h2h = sum(1.0 if a > b else 0.5 if a == b else 0.0 for a, b in zip(total, opp)) / n if opp else 0.0
    med = sum(1 for a, b in zip(total, bar) if a > b) / n if bar else 0.0
    return h2h, med


def _sd(xs: list[float]) -> float:
    m = sum(xs) / len(xs)
    return (sum((x - m) ** 2 for x in xs) / len(xs)) ** 0.5


def choose(slots, pool: list[dict], value: dict, draws: dict, opp: list[float] | None, bar: list[float] | None,
           *, sound=None, base: list | None = None, max_swaps: int = 2, min_gain: float = MIN_GAIN,
           max_loss: float = MAX_LOSS) -> dict:
    """The lineup that maximises expected win points, or the median lineup when nothing beats it
    by min_gain.

    pool   the players who may start ({"id", "pos"}), as for lineup.best_lineup.
    value  {id: median points}: the lineup rule's own numbers (base lineup and seating).
    draws  player_draws output for (at least) the pool; my own players use their raw chance.
    opp    the opponent's simulated totals; bar: median_bar of the other teams (None: no median game).
    sound  sound(player) -> bool: may he be swapped in or out (default: chance of playing >= SOUND_P).
    base   the median lineup ([id or None per slot]); default lineup.best_lineup on value.
    Returns {"ids": [id or None per slot], "base_ids", "gain" (expected win points over the median
    lineup), "base": (h2h, median), "pick": (h2h, median), "changed": bool, "why": None | "floor" |
    "ceiling", "favoured": bool, "into": [ids], "out": [ids]}."""
    slots = list(slots)
    if base is None:
        base = LU.best_lineup(slots, pool, value)
    by_id = {p["id"]: p for p in pool}
    starters = [i for i in base if i is not None]
    if sound is None:
        def sound(p):
            d = draws.get(p["id"])
            return d is not None and d["pp"] >= SOUND_P
    n = len(next(iter(draws.values()))["pts"]) if draws else 0
    vec = {i: masked(draws[i]) for i in by_id if i in draws}
    zero = [0.0] * n
    base_tot = [sum(xs) for xs in zip(*(vec.get(i, zero) for i in starters))] if starters else zero
    b_h, b_m = win_points(base_tot, opp, bar)
    res = {"ids": list(base), "base_ids": list(base), "gain": 0.0, "base": (b_h, b_m), "pick": (b_h, b_m),
           "changed": False, "why": None, "favoured": b_h >= 0.5, "into": [], "out": []}
    if not n or (opp is None and bar is None):
        return res
    outs = [i for i in starters if i in vec and sound(by_id[i])]
    ins = [p["id"] for p in pool if p["id"] not in starters and p["id"] in vec and sound(p)
           and value.get(p["id"], 0.0) > 0]
    base_med = sum(value.get(i, 0.0) for i in starters)
    pos_of = {i: by_id[i]["pos"] for i in by_id}
    best = (b_h + b_m, None)
    for k in range(1, max_swaps + 1):
        for o in combinations(outs, k):
            for i in combinations(ins, k):
                loss = sum(value.get(x, 0.0) for x in o) - sum(value.get(x, 0.0) for x in i)
                if loss > max_loss:
                    continue
                keep = [x for x in starters if x not in o]
                if not LU.feasible([pos_of[x] for x in keep + list(i)], slots):
                    continue
                tot = base_tot
                for x in o:
                    tot = [a - b for a, b in zip(tot, vec[x])]
                for x in i:
                    tot = [a + b for a, b in zip(tot, vec[x])]
                h, m = win_points(tot, opp, bar)
                if h + m > best[0] + 1e-12:
                    best = (h + m, (o, i, tot, h, m))
    if best[1] is None or best[0] - (b_h + b_m) < min_gain:
        return res
    o, i, tot, h, m = best[1]
    chosen = [x for x in starters if x not in o] + list(i)
    ids = LU.best_lineup(slots, [by_id[x] for x in chosen], value)
    res.update(ids=ids, gain=round(best[0] - (b_h + b_m), 4), pick=(h, m), changed=True,
               why="floor" if _sd(tot) < _sd(base_tot) else "ceiling", into=list(i), out=list(o))
    return res


def reason(res: dict) -> str | None:
    """The short reason the page adds to a lineup line the win pick changed (no numbers)."""
    if not res.get("changed"):
        return None
    if res["why"] == "floor":
        return "the higher floor: you're favoured" if res["favoured"] else "the higher floor"
    return "the higher ceiling: you need points" if not res["favoured"] else "the higher ceiling"
