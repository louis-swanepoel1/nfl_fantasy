"""Stage 10 (bid ladder): the scores. Reads build.py's seats; writes one results JSON and the registry.

    python3 scripts/dev/stage10/score.py --seats <scratch>/seats.json --out <scratch>/results.json \
        [--boards <dir of published boards>] [--record]
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import bid_value as bv  # noqa: E402
import go_for_it as gfi  # noqa: E402
import protocol  # noqa: E402

REG = ROOT / "reports" / "registry" / "stage10_bid_ladder.jsonl"
IDEA = "bid_ladder"
SKILL = ("QB", "RB", "WR", "TE")
TODAY = (0.75, 0.9, 1.1)


def ladder(s: dict, q: float = 0.75, cq: float = 0.9, m: float = 1.1) -> int:
    """bid_value.suggest_bid + importance's bench rule with the three rungs as arguments (the replay's cap)."""
    mk = s["mk"]
    left = s["left"]
    v = max(0.0, min(s["value"], left))
    likely, pq, pc = mk["0.5"], mk[str(q)], mk[str(cq)]
    if v < 1:
        return 0
    vd = min(bv.dollars(v), int(math.floor(left)))
    if vd < bv.dollars(likely):
        sug = 1
    else:
        if s["need"]:
            target = max(pc, pq, likely) + 1
        elif s["class"] == "starter now":
            target = max(pq, likely) + 1
        else:
            target = math.ceil(likely * m + 0.5)
        target = max(target, math.ceil(likely) + 1) if likely >= 1 else max(target, 1)
        sug = int(min(vd, target, left))
    if s["class"] == "bench" and sug > 1:
        sug = 1
    return min(sug, int(math.floor(max(0.0, left))))


def wins(b: int, s: dict) -> bool:
    return b >= 1 and (s["top_rival"] is None or b > s["top_rival"])


def surplus(b: int, s: dict, k: float = 1.0) -> float:
    return (k * min(s["value"], s["left"]) - b) if wins(b, s) else 0.0


def csum(seats, f):
    """Total of f over seats and its SE clustered by season-week."""
    cl = defaultdict(float)
    for s in seats:
        cl[(s["season"], s["week"])] += f(s)
    xs = list(cl.values())
    n = len(xs)
    tot = sum(xs)
    if n < 2:
        return tot, None
    mu = tot / n
    return tot, math.sqrt(n / (n - 1) * sum((x - mu) ** 2 for x in xs))


def summary(seats, bid, k=1.0):
    won = [s for s in seats if wins(bid(s), s)]
    return {"n": len(seats), "bids": sum(1 for s in seats if bid(s) >= 1), "won": len(won),
            "contested_won": sum(1 for s in won if s["contested"]),
            "faab": sum(bid(s) for s in won),
            "over_second": sum(bid(s) - ((s["top_rival"] or 0) + 1) for s in won if s["contested"])
            + sum(bid(s) - 1 for s in won if not s["contested"]),
            "surplus": round(sum(surplus(bid(s), s, k) for s in seats), 1)}


def grid_eval(seats, grid, mk_bid, today, k=1.0):
    """Per value: totals, per season, the paired difference to today's value (clustered SE); the nested pick."""
    seasons = sorted({s["season"] for s in seats})
    out = {"values": {}, "nested": {}}
    for g in grid:
        b = mk_bid(g)
        d, se = csum(seats, lambda s: surplus(b(s), s, k) - surplus(mk_bid(today)(s), s, k))
        out["values"][str(g)] = summary(seats, b, k) | {
            "by_season": {y: round(sum(surplus(b(s), s, k) for s in seats if s["season"] == y), 1) for y in seasons},
            "d_vs_today": round(d, 1), "se": se and round(se, 1), "z": (round(d / se, 2) if se else None)}
    picks, tot = {}, []
    for y in seasons[1:]:
        tr = [s for s in seats if s["season"] < y]
        best = max(grid, key=lambda g: (sum(surplus(mk_bid(g)(s), s, k) for s in tr), -abs(g - today)))
        picks[y] = best
        tot += [(s, best) for s in seats if s["season"] == y]
    cl = defaultdict(float)
    for s, g in tot:
        cl[(s["season"], s["week"])] += surplus(mk_bid(g)(s), s, k) - surplus(mk_bid(today)(s), s, k)
    xs = list(cl.values())
    D = sum(xs)
    se = math.sqrt(len(xs) / (len(xs) - 1) * sum((x - D / len(xs)) ** 2 for x in xs)) if len(xs) > 1 else None
    out["nested"] = {"picks": picks, "d_vs_today": round(D, 1), "se": se and round(se, 1),
                     "z": (round(D / se, 2) if se else None),
                     "by_season": {y: round(sum(surplus(mk_bid(g)(s), s, k) - surplus(mk_bid(today)(s), s, k)
                                                for s, g in tot if s["season"] == y), 1) for y in seasons[1:]}}
    return out


def real_dollars(s):
    """What the winner got, in his own dollars: lineup points over his bench, weighted as the rule weights weeks."""
    w = bv.week_weights(s["week"], 0.5)
    return sum(w.get(x, 0.0) * par for x, st, par in s.get("real") or []) * s["dpp"]


def ols(X, y, groups):
    import numpy as np
    X, y = np.asarray(X, float), np.asarray(y, float)
    bread = np.linalg.inv(X.T @ X)
    beta = bread @ X.T @ y
    e = y - X @ beta
    meat = np.zeros((X.shape[1],) * 2)
    for g in set(groups):
        i = [j for j, gg in enumerate(groups) if gg == g]
        sc = X[i].T @ e[i]
        meat += np.outer(sc, sc)
    V = bread @ meat @ bread
    return [round(float(b), 4) for b in beta], [round(float(math.sqrt(max(V[j, j], 0))), 4) for j in range(len(beta))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seats", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--boards", default="")
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args()
    D = json.loads(Path(a.seats).read_text())
    seats, claims = D["seats"], D["claims"]
    R = {}
    skill = [s for s in seats if s["pos"] in SKILL]
    kdef = [s for s in seats if s["pos"] not in SKILL]

    # --- control: the parameterised ladder reproduces the replayed bid; today's value against itself is 0
    mism = sum(1 for s in seats if ladder(s) != (s["ours"] if s["pos"] in SKILL else ladder(s)))
    R["control"] = {"ladder_mismatch_skill": mism, "seats": len(seats), "skill": len(skill), "kdef": len(kdef),
                    "no_change": grid_eval(skill, [0.75], lambda g: (lambda s: ladder(s, q=g)), 0.75)["values"]["0.75"]["d_vs_today"]}

    # --- value per dollar
    won = [s for s in seats if s["won"]]
    vpd = {}
    for name, sel in [("all", lambda s: True)] + [(str(y), (lambda s, y=y: s["season"] == y)) for y in (2023, 2024, 2025, 2026)] + [
            ("$0-1", lambda s: s["bid"] <= 1), ("$2-5", lambda s: 2 <= s["bid"] <= 5), ("$6-15", lambda s: 6 <= s["bid"] <= 15),
            ("$16-40", lambda s: 16 <= s["bid"] <= 40), ("$41+", lambda s: s["bid"] >= 41),
            ("skill", lambda s: s["pos"] in SKILL), ("K/DEF", lambda s: s["pos"] not in SKILL)]:
        xs = [s for s in won if sel(s) and s.get("real") is not None]
        par = [sum(p for _, st, p in s["real"]) for s in xs]
        st = [sum(1 for _, t, _ in s["real"] if t) for s in xs]
        bid = sum(s["bid"] for s in xs)
        vpd[name] = {"n": len(xs), "bid_total": bid, "pts_over_bench": round(sum(par), 0), "starts": sum(st),
                     "pts_per_dollar": round(sum(par) / bid, 3) if bid else None,
                     "dollars_per_start": round(bid / sum(st), 1) if sum(st) else None,
                     "pts_per_claim": round(sum(par) / len(xs), 2) if xs else None,
                     "pts_per_start": round(sum(par) / sum(st), 2) if sum(st) else None}
    R["value_per_dollar"] = vpd
    R["rule_pts_per_dollar"] = {"median_1_over_dpp": round(statistics.median(1 / s["dpp"] for s in seats if s["dpp"] > 0), 2),
                                "p25": round(statistics.quantiles([1 / s["dpp"] for s in seats if s["dpp"] > 0], n=4)[0], 2),
                                "p75": round(statistics.quantiles([1 / s["dpp"] for s in seats if s["dpp"] > 0], n=4)[2], 2)}
    R["unspent"] = {y: {"share": round(1 - sum(max(v, 0) for v in d["spent"].values()) / (d["budget"] * d["teams"]), 3),
                        "teams_over_10pct_left": sum(1 for v in d["spent"].values() if d["budget"] - v > 0.1 * d["budget"])}
                    for y, d in D["left"].items()}

    # --- realised value against the rule's value (winners, skill)
    ws = [s for s in won if s["pos"] in SKILL and s.get("real") is not None]
    X = [[1.0, min(s["value"], s["left"])] for s in ws]
    y = [real_dollars(s) for s in ws]
    b, se = ols(X, y, [(s["season"], s["week"]) for s in ws])
    b0, se0 = ols([[x[1]] for x in X], y, [(s["season"], s["week"]) for s in ws])
    R["realised_slope"] = {"n": len(ws), "intercept": b[0], "slope": b[1], "se": se, "through_origin": b0[0], "se0": se0[0],
                           "mean_value": round(sum(x[1] for x in X) / len(X), 2), "mean_real": round(sum(y) / len(y), 2),
                           "by_class": {c: {"n": len(z), "mean_value": round(sum(min(s["value"], s["left"]) for s in z) / len(z), 2),
                                            "mean_real": round(sum(real_dollars(s) for s in z) / len(z), 2)}
                                        for c in bv.CLASSES if (z := [s for s in ws if s["class"] == c])}}
    K = max(0.0, b0[0])

    # --- primary and the two other rungs
    now = [s for s in skill if s["class"] == "starter now" and not s["need"]]
    need = [s for s in skill if s["need"]]
    rest = [s for s in skill if s["class"] != "starter now" and not s["need"]]
    R["cells"] = {"starter_now": len(now), "need": len(need), "later": len(rest),
                  "below_market_or_capped_now": sum(1 for s in now if ladder(s) < max(s["mk"]["0.75"], s["mk"]["0.5"]) + 1)}
    R["ladder_q"] = grid_eval(skill, [0.5, 0.6, 0.75, 0.9], lambda g: (lambda s: ladder(s, q=g)), 0.75)
    R["ladder_q_now_only"] = grid_eval(now, [0.5, 0.6, 0.75, 0.9], lambda g: (lambda s: ladder(s, q=g)), 0.75)
    R["ladder_q_realised_k"] = grid_eval(skill, [0.5, 0.6, 0.75, 0.9], lambda g: (lambda s: ladder(s, q=g)), 0.75, k=K)
    R["chase_q"] = grid_eval(need, [0.75, 0.9, 0.95], lambda g: (lambda s: ladder(s, cq=g)), 0.9) if len(need) > 5 else {"n": len(need)}
    R["no_rush"] = grid_eval(rest, [1.0, 1.1, 1.25, 1.5], lambda g: (lambda s: ladder(s, m=g)), 1.1)
    R["kdef_today"] = summary(kdef, lambda s: s["ours"])

    # --- P(win | bid) and the bid that maximises P(win | b)(V - b)
    def cell(s):
        return ("now" if s["class"] == "starter now" else "later", "main" if s["main_run"] else "other")
    fr = (0.005, 0.01, 0.02, 0.03, 0.05, 0.08, 0.12, 0.2, 0.3, 0.5)
    curve = {}
    for c in sorted({cell(s) for s in skill}) + [("kdef", "main"), ("kdef", "other")]:
        xs = [s for s in (skill if c[0] != "kdef" else kdef) if (cell(s) == c if c[0] != "kdef" else
                                                               ("main" if s["main_run"] else "other") == c[1])]
        r = [(-1.0 if s["top_rival"] is None else s["top_rival"] / s["avg_left"]) for s in xs if s["avg_left"] > 0]
        curve["/".join(c)] = {"n": len(r), "uncontested": round(sum(1 for x in r if x < 0) / len(r), 3),
                              "p_win": {str(f): round(sum(1 for x in r if x < f) / len(r), 3) for f in fr},
                              "by_season_uncontested": {y: round(sum(1 for s in xs if s["season"] == y and s["top_rival"] is None)
                                                               / max(1, sum(1 for s in xs if s["season"] == y)), 3)
                                                        for y in (2023, 2024, 2025, 2026)}}
    R["p_win"] = curve

    def bstar(s, pool, k=1.0):
        v = min(bv.dollars(k * min(s["value"], s["left"])), int(math.floor(s["left"])))
        if v < 1 or not pool:
            return 0
        best, bb = -1.0, 0
        for b in range(1, v + 1):
            f = b / s["avg_left"]
            e = sum(1 for x in pool if x < f) / len(pool) * (k * min(s["value"], s["left"]) - b)
            if e > best + 1e-9:
                best, bb = e, b
        return bb
    pools = {}
    for y in (2023, 2024, 2025, 2026):
        for c in {cell(s) for s in skill}:
            pools[(y, c)] = [(-1.0 if s["top_rival"] is None else s["top_rival"] / s["avg_left"])
                             for s in skill if s["season"] != y and cell(s) == c and s["avg_left"] > 0]
    for s in skill:
        s["_bstar"] = bstar(s, pools[(s["season"], cell(s))])
        s["_bstar_k"] = bstar(s, pools[(s["season"], cell(s))], K)
    d, se = csum(skill, lambda s: surplus(s["_bstar"], s) - surplus(ladder(s), s))
    R["optimal_bid"] = {"today": summary(skill, ladder), "bstar": summary(skill, lambda s: s["_bstar"]),
                        "bstar_realised_k": summary(skill, lambda s: s["_bstar_k"], K), "today_realised_k": summary(skill, ladder, K),
                        "k": round(K, 3), "d_vs_today": round(d, 1), "se": round(se, 1), "z": round(d / se, 2),
                        "by_season": {y: round(sum(surplus(s["_bstar"], s) - surplus(ladder(s), s) for s in skill if s["season"] == y), 1)
                                      for y in (2023, 2024, 2025, 2026)}}
    typical = {}
    for c in sorted({cell(s) for s in skill}):
        pool = [x for y in (2023,) for x in []] or [(-1.0 if s["top_rival"] is None else s["top_rival"] / s["avg_left"])
                                                     for s in skill if cell(s) == c and s["avg_left"] > 0]
        typical["/".join(c)] = {}
        for V in (3, 5, 10, 20, 40, 80):
            fake = {"value": V, "left": 250.0, "avg_left": 150.0}
            b_ = bstar(fake, pool)
            typical["/".join(c)][str(V)] = {"bstar": b_, "p_win": round(sum(1 for x in pool if x < b_ / 150.0) / len(pool), 3),
                                            "p_win_at_1": round(sum(1 for x in pool if x < 1 / 150.0) / len(pool), 3)}
    R["optimal_typical_at_150_left"] = typical
    # where b* sits in the comparable-wins market (seats that start now, worth at least the 75th percentile + 1)
    free = [s for s in now if min(bv.dollars(s["value"]), int(s["left"])) >= max(s["mk"]["0.75"], s["mk"]["0.5"]) + 1]

    def place(s):
        b_ = s["_bstar"]
        for q in ("0.5", "0.6", "0.75", "0.9", "0.95"):
            if b_ <= s["mk"][q]:
                return "<=" + q
        return ">0.95"
    pl = defaultdict(int)
    for s in free:
        pl[place(s)] += 1
    R["bstar_market_place"] = {"n": len(free), "share": {k_: round(v / max(1, len(free)), 3) for k_, v in sorted(pl.items())},
                               "median_bstar": statistics.median([s["_bstar"] for s in free]) if free else None,
                               "median_p75_plus_1": statistics.median([max(s["mk"]["0.75"], s["mk"]["0.5"]) + 1 for s in free]) if free else None,
                               "median_likely": statistics.median([s["mk"]["0.5"] for s in free]) if free else None}
    # is the market's quantile a win rate? the share of seats a bid at quantile q (uncapped) would win
    R["market_q_win_rate"] = {c: {q: round(sum(1 for s in xs if (s["top_rival"] is None or math.ceil(s["mk"][q]) + (1 if q != "0.5" else 0) > s["top_rival"])) / len(xs), 3)
                                  for q in ("0.5", "0.6", "0.75", "0.9", "0.95")} | {"n": len(xs)}
                              for c, xs in (("now", now + need), ("later", rest), ("now_contested", [s for s in now + need if s["contested"]])) if xs}

    # --- Go for it (stand-in class)
    seat_of = {(s["season"], s["week"], s["run"], s["pid"]): s for s in seats if s["won"]}
    cc = sorted((r for r in claims if r.get("class_first") and r.get("winner") is not None),
                key=lambda r: (r["season"], r["week"], r["run"]))
    for r in cc:
        s = seat_of.get((r["season"], r["week"], r["run"], r["pid"]))
        dpl = bv.dollars_per_point(r["avg_left"], bv.week_weights(r["week"], 0.5))
        wts = bv.week_weights(r["week"], 0.5)
        r["_vr"] = sum(wts.get(x, 0) * par for x, st, par in (s or {}).get("real") or []) * dpl
        r["_g"] = gfi.GROUP[r["pos"]]
    def gfi_eval(q, last_n=None, min_n=gfi.MIN_CLAIMS):
        rows = []
        for i, r in enumerate(cc):
            prior = [x["paid"] for x in cc[:i] if x["_g"] == r["_g"] and (x["season"], x["week"]) < (r["season"], r["week"])]
            if last_n:
                prior = prior[-last_n:]
            if len(prior) < min_n:
                continue
            price = int(round(gfi.quantile([float(x) for x in prior], q)))
            w_ = price > r["paid"]
            rows.append({"season": r["season"], "week": r["week"], "g": r["_g"], "price": price, "won": w_,
                         "sur": (r["_vr"] - price) if w_ else 0.0, "contested": (r.get("second") is not None)})
        return rows
    g = {}
    base = {(x["season"], x["week"], x["g"], i): x for i, x in enumerate(gfi_eval(0.75))}
    for q in (0.5, 0.6, 0.75, 0.9, 0.95):
        rows = gfi_eval(q)
        wn = [x for x in rows if x["won"]]
        dd = [a_["sur"] - b_["sur"] for a_, b_ in zip(rows, gfi_eval(0.75))]
        cl = defaultdict(float)
        for x, d_ in zip(rows, dd):
            cl[(x["season"], x["week"])] += d_
        xs = list(cl.values())
        Dq = sum(xs)
        se_ = math.sqrt(len(xs) / (len(xs) - 1) * sum((x - Dq / len(xs)) ** 2 for x in xs)) if len(xs) > 1 else None
        g[str(q)] = {"n": len(rows), "win_rate": round(len(wn) / len(rows), 3) if rows else None,
                     "mean_price": round(sum(x["price"] for x in rows) / len(rows), 1) if rows else None,
                     "faab_on_wins": sum(x["price"] for x in wn), "surplus": round(sum(x["sur"] for x in rows), 0),
                     "d_vs_075": round(Dq, 0), "se": se_ and round(se_, 0),
                     "by_group": {gg: {"n": sum(1 for x in rows if x["g"] == gg), "win_rate": round(sum(1 for x in wn if x["g"] == gg) / max(1, sum(1 for x in rows if x["g"] == gg)), 3),
                                       "mean_price": round(sum(x["price"] for x in rows if x["g"] == gg) / max(1, sum(1 for x in rows if x["g"] == gg)), 1),
                                       "surplus": round(sum(x["sur"] for x in rows if x["g"] == gg), 0)} for gg in ("RB", "WR/TE")},
                     "by_season": {y: {"n": sum(1 for x in rows if x["season"] == y), "win_rate": round(sum(1 for x in wn if x["season"] == y) / max(1, sum(1 for x in rows if x["season"] == y)), 3),
                                       "surplus": round(sum(x["sur"] for x in rows if x["season"] == y), 0)} for y in (2023, 2024, 2025, 2026)}}
    R["go_for_it_q"] = {"class_claims": len(cc), "by_group": {gg: sum(1 for r in cc if r["_g"] == gg) for gg in ("RB", "WR/TE")},
                        "contested": sum(1 for r in cc if r.get("second") is not None),
                        "paid_quantiles": {gg: [gfi.quantile([float(r["paid"]) for r in cc if r["_g"] == gg], q) for q in (0.5, 0.75, 0.9)] for gg in ("RB", "WR/TE")},
                        "mean_real_value": round(sum(r["_vr"] for r in cc) / len(cc), 1), "median_real_value": round(statistics.median(r["_vr"] for r in cc), 1),
                        "grid": g}
    R["min_claims"] = {str(n): (lambda rows: {"n": len(rows), "win_rate": round(sum(1 for x in rows if x["won"]) / len(rows), 3) if rows else None,
                                              "mean_price": round(sum(x["price"] for x in rows) / len(rows), 1) if rows else None,
                                              "price_sd_within_group": round(statistics.pstdev([x["price"] for x in rows if x["g"] == "RB"]), 1) if sum(1 for x in rows if x["g"] == "RB") > 1 else None})(
        gfi_eval(0.75, last_n=(None if n == "all" else n), min_n=(gfi.MIN_CLAIMS if n == "all" else n))) for n in (4, 8, 12, 16, "all")}
    first8 = {}
    for gg in ("RB", "WR/TE"):
        xs = [r for r in cc if r["_g"] == gg]
        first8[gg] = (f"{xs[7]['season']} W{xs[7]['week']}" if len(xs) >= 8 else None)
    R["min_claims"]["eighth_claim_at"] = first8

    # --- future: did the league pay for next season?
    kept = {int(y): set(v) for y, v in D["kept"].items()}
    fw = [s for s in won if s["pos"] in SKILL and (s["season"] + 1) in kept and s["avg_left"] > 0]
    yv = [s["bid"] / s["avg_left"] for s in fw]
    Xf = [[1.0, min(s["value"], s["left"]) / s["avg_left"], 1.0 if s["pid"] in kept[s["season"] + 1] else 0.0,
           1.0 if s["week"] >= 10 else 0.0] for s in fw]
    bf, sf = ols(Xf, yv, [(s["season"], s["week"]) for s in fw])
    kc = [s for s in fw if s["pid"] in kept[s["season"] + 1]]
    R["future"] = {"n": len(fw), "kept_next_season": len(kept and kc), "kept_by_claimer_season": {y: sum(1 for s in kc if s["season"] == y) for y in (2023, 2024, 2025)},
                   "coef": dict(zip(("intercept", "value_share", "kept", "week10+"), bf)), "se": dict(zip(("intercept", "value_share", "kept", "week10+"), sf)),
                   "median_bid_kept": statistics.median([s["bid"] for s in kc]) if kc else None,
                   "median_bid_other": statistics.median([s["bid"] for s in fw if s not in kc]),
                   "kept_bids": sorted(s["bid"] for s in kc), "kept_weeks": sorted(s["week"] for s in kc)}
    if a.boards:
        rows, bind, pos_fut = 0, 0, 0
        for f in sorted(Path(a.boards).glob("*.json")):
            w = (json.loads(f.read_text()).get("waivers") or {})
            fl = w.get("faab_left") or 0
            for t in w.get("targets") or []:
                im = t.get("importance") or {}
                if "future_dollars" in im:
                    rows += 1
                    pos_fut += im["future_dollars"] > 0
                    bind += fl > 0 and im["future_dollars"] >= round(bv.FUTURE_CAP * fl, 1) - 0.05 and im["future_dollars"] > 0
        R["future"]["boards"] = {"rows": rows, "future_over_0": pos_fut, "cap_binds": bind}

    # --- small bars
    wn = [s for s in won if s["pos"] in SKILL and s.get("real")]
    bins = [("<=0", -1e9, 0.0001), ("0-0.3", 0.0001, 0.3), ("0.3-1", 0.3, 1.0), ("1-3", 1.0, 3.0), ("3+", 3.0, 1e9)]
    msg = {}
    for name, lo, hi in bins:
        xs = [s for s in wn if lo <= (s["gain_proj"] or 0.0) < hi]
        if xs:
            st = [s["real"][0][1] for s in xs]
            par = [s["real"][0][2] for s in xs if s["real"][0][1]]
            msg[name] = {"n": len(xs), "started": round(sum(st) / len(xs), 3),
                         "par_if_started": round(sum(par) / len(par), 2) if par else None,
                         "par_se": round(statistics.pstdev(par) / math.sqrt(len(par)), 2) if len(par) > 1 else None,
                         "par_per_claim": round(sum(par) / len(xs), 2)}
    R["min_start_gain"] = msg
    cal = defaultdict(lambda: [0, 0])
    cal_g = defaultdict(lambda: [0, 0])
    for s in wn:
        on = {x: st for x, st, _ in s["real"]}
        for x, p, gn, starts in s["later"]:
            if x > s["week"] + 4 or x not in on:
                continue
            b_ = "0-0.1" if p < 0.1 else "0.1-0.3" if p < 0.3 else "0.3-0.5" if p < 0.5 else "0.5-0.7" if p < 0.7 else "0.7-0.9" if p < 0.9 else "0.9-1"
            cal[b_][0] += 1
            cal[b_][1] += on[x]
            if p >= 0.5:
                gb = "gain<1" if gn < 1 else "gain 1-3" if gn < 3 else "gain 3+"
                cal_g[gb][0] += 1
                cal_g[gb][1] += on[x]
    R["soon"] = {"p_start_calibration": {k_: {"n": v[0], "started": round(v[1] / v[0], 3)} for k_, v in sorted(cal.items())},
                 "p_start_50plus_by_gain": {k_: {"n": v[0], "started": round(v[1] / v[0], 3)} for k_, v in sorted(cal_g.items())},
                 "by_class": {c: {"n": len(z), "any_start_next4": round(sum(1 for s in z if any(st for x, st, _ in s["real"] if s["week"] < x <= s["week"] + 4)) / len(z), 3),
                                  "starts_next4": round(sum(sum(1 for x, st, _ in s["real"] if st and s["week"] < x <= s["week"] + 4) for s in z) / len(z), 2),
                                  "par_next4": round(sum(sum(p for x, st, p in s["real"] if s["week"] < x <= s["week"] + 4) for s in z) / len(z), 2)}
                              for c in bv.CLASSES if (z := [s for s in wn if s["class"] == c])}}
    Path(a.out).write_text(json.dumps(R, indent=1, default=str))
    if a.record:
        r = protocol.Registry(REG)
        for v in ("ladder_q", "chase_q", "no_rush", "optimal_bid", "go_for_it_q", "future"):
            r.record(IDEA, v, R[v])
        r.record(IDEA, "value_per_dollar", {"table": R["value_per_dollar"], "rule": R["rule_pts_per_dollar"], "unspent": R["unspent"]})
        r.record(IDEA, "small_bars", {"min_start_gain": R["min_start_gain"], "soon": R["soon"], "min_claims": R["min_claims"]})
    print(json.dumps(R, indent=1, default=str))


if __name__ == "__main__":
    main()
