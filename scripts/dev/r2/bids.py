"""Round 2 redo: the bid rungs and the Go for it price (see register.py).

    python3 scripts/dev/r2/bids.py <scratchpad>       # reads <scratchpad>/r2/seats.json (seats_wide.py); writes r2/bids.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "stage10"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bid_value as bv  # noqa: E402
import derive as D  # noqa: E402
import go_for_it as G4  # noqa: E402
import score as S10  # noqa: E402

SKILL = ("QB", "RB", "WR", "TE")
QGRID = [round(0.05 * i, 2) for i in range(1, 20)] + [0.975, 0.99]
MGRID = [round(0.5 + 0.1 * i, 1) for i in range(16)]
PGRID = [round(0.1 * i, 1) for i in range(1, 10)]
SGRID = [round(0.25 * i, 2) for i in range(13)]
GGRID = [round(0.1 * i, 1) for i in range(31)] + [round(3.5 + 0.5 * i, 1) for i in range(10)]     # 0 to 8
BANDS = {"w1_6": (1, 6), "w7_12": (7, 12), "w13_17": (13, 17)}


def ladder(s, q=0.75, m=1.1, cls=None):
    """bid_value.suggest_bid as live today (LADDER_TUNED on: an empty spot reads the same quantile as 'starts now'),
    each rung an argument. Under the 50th percentile the rule's own floor (the market's likely price) is lowered
    with it, so the grid can run below 0.5."""
    cls = cls or s["class"]
    mk, left = s["mk"], s["left"]
    v = max(0.0, min(s["value"], left))
    likely, pq = mk["0.5"], mk[str(q)]
    if v < 1:
        return 0
    vd = min(bv.dollars(v), int(math.floor(left)))
    if vd < bv.dollars(likely):
        sug = 1
    else:
        if s["need"] or cls == "starter now":
            fl = min(likely, pq)
            target = max(pq, fl) + 1
        else:
            fl = likely
            target = math.ceil(likely * m + 0.5)
        target = max(target, math.ceil(fl) + 1) if fl >= 1 else max(target, 1)
        sug = int(min(vd, target, left))
    if cls == "bench" and sug > 1:
        sug = 1
    return min(sug, int(math.floor(max(0.0, left))))


def wins(b, s):
    return b >= 1 and (s["top_rival"] is None or b > s["top_rival"])


def surplus_real(b, s):
    return (S10.real_dollars(s) - b) if wins(b, s) else 0.0


def surplus_proj(b, s):
    return (min(s["value"], s["left"]) - b) if wins(b, s) else 0.0


def soon_class(s, P=0.5, Gn=1.0, g=0.3):
    """The seat's class with the three small bars as arguments (bid_value.classify on the seat's stored weeks)."""
    gn = s["gain_now"] or 0.0
    if s["class"] == "starter now":
        now = gn >= g or g <= 0.3            # a stored start cleared 0.3 on the rule's own gain
        if g > 0.3:
            now = gn >= g
    else:
        now = g < 0.3 and gn >= max(g, 1e-9)
    if now:
        return "starter now"
    for _, p, gain, st in s["later"]:
        st_g = (st and (gain >= g or g <= 0.3)) or (g < 0.3 and gain >= max(g, 1e-9))
        if st_g or (p >= P and gain >= Gn):
            return "starter soon"
    return "bench"


def mats(seats, grid, bid_of):
    win = [s for s in seats if s["won"] and s.get("real") is not None]
    MB = np.array([[surplus_real(bid_of(s, g), s) for g in grid] for s in win], float).reshape(len(win), len(grid))
    MA = np.array([[surplus_proj(bid_of(s, g), s) for g in grid] for s in seats], float).reshape(len(seats), len(grid))
    f = lambda xs, k: np.array([k(s) for s in xs])           # noqa: E731
    return win, MB, MA, f


def pos_class(s):
    return "RB" if s["pos"] == "RB" else ("QB" if s["pos"] == "QB" else "WR_TE")


def rung(name, seats, grid, bid_of, today, out, cells=True):
    win, MB, MA, f = mats(seats, grid, bid_of)
    cl = f(win, lambda s: s["season"] * 100 + s["week"]); season = f(win, lambda s: s["season"])
    r = D.readings(MB, cl, season, grid, today)
    cla = f(seats, lambda s: s["season"] * 100 + s["week"]); sea = f(seats, lambda s: s["season"])
    a = D.readings(MA, cla, sea, grid, today)
    pi = int(np.argmin(np.abs(np.asarray(grid) - r["proposed"]))); ti = int(np.argmin(np.abs(np.asarray(grid) - today)))
    t, se, z = D.tot_se(MA[:, pi] - MA[:, ti], cla)
    k26 = sea == 2026
    t26, se26, z26 = D.tot_se((MA[:, pi] - MA[:, ti])[k26], cla[k26])
    r["all_seats_at_proposed"] = {"d": round(t, 1), "z": z and round(z, 2), "z_2026": z26 and round(z26, 2)}
    r["adopt"] = bool(r["sound"] and (z is None or z >= -1) and not r["same_as_today"])
    b_t = [bid_of(s, today) for s in win]; b_p = [bid_of(s, r["proposed"]) for s in win]
    r["wins_faab"] = {"today": [sum(wins(b, s) for b, s in zip(b_t, win)), sum(b for b, s in zip(b_t, win) if wins(b, s))],
                      "proposed": [sum(wins(b, s) for b, s in zip(b_p, win)), sum(b for b, s in zip(b_p, win) if wins(b, s))],
                      "bids_changed": sum(1 for x, y in zip(b_t, b_p) if x != y)}
    r["table"] = [{"g": g, "won": sum(wins(bid_of(s, g), s) for s in win), "faab": sum(bid_of(s, g) for s in win if wins(bid_of(s, g), s))}
                  for g in grid]
    print(name, "realised (winners' seats):", D.brief(r), "\n   all seats at proposed", r["all_seats_at_proposed"], "adopt", r["adopt"], r["wins_faab"])
    print("   all seats, projected worth:", D.brief(a))
    r["all_seats"] = a
    if cells:
        r["cells"] = {}
        for cname, k in ([(c, f(win, pos_class) == c) for c in ("RB", "WR_TE", "QB")]
                         + [(b, (f(win, lambda s: s["week"]) >= lo) & (f(win, lambda s: s["week"]) <= hi)) for b, (lo, hi) in BANDS.items()]
                         + [("era_2023_24", season <= 2024), ("era_2025_26", season >= 2025),
                            ("contested", f(win, lambda s: bool(s["contested"]))), ("uncontested", ~f(win, lambda s: bool(s["contested"]))),
                            ("main_run", f(win, lambda s: bool(s["main_run"]))), ("need", f(win, lambda s: bool(s["need"])))]):
            if k.sum() >= 10:
                r["cells"][cname] = D.interaction(MB, cl, k, grid)
                print("   cell", cname, r["cells"][cname])
    out[name] = r
    return r


def go_for_it(D_, seats, out):
    claims = D_["claims"]
    cc = sorted((c for c in claims if c.get("class_first") and c.get("winner") is not None),
                key=lambda c: (c["season"], c["week"], c["run"], c["pid"]))
    seat = {(s["season"], s["week"], s["pid"], s["rid"]): s for s in seats if s["won"]}
    rows = []
    for c in cc:
        g = "RB" if c["pos"] == "RB" else "WR/TE"
        earlier = [x["paid"] or 0 for x in cc if ("RB" if x["pos"] == "RB" else "WR/TE") == g
                   and (x["season"], x["week"]) < (c["season"], c["week"])]
        if len(earlier) < G4.MIN_CLAIMS:
            continue
        s = seat.get((c["season"], c["week"], c["pid"], c["winner"]))
        rows.append({"c": c, "g": g, "earlier": earlier, "real": S10.real_dollars(s) if s and s.get("real") is not None else 0.0,
                     "paid": c["paid"] or 0, "contested": (c.get("n_bidders") or 0) >= 2})
    n = len(rows)
    grid = [round(0.05 * i, 2) for i in range(2, 20)] + [0.975, 0.99]
    rules = {"all": lambda e: e, "last8": lambda e: e[-8:], "last12": lambda e: e[-12:], "last16": lambda e: e[-16:]}
    res = {"class_claims": len(cc), "priced": n, "mean_real": round(float(np.mean([r["real"] for r in rows])), 1),
           "median_real": round(float(np.median([r["real"] for r in rows])), 1),
           "mean_paid": round(float(np.mean([r["paid"] for r in rows])), 1),
           "contested": sum(r["contested"] for r in rows), "by_rule": {}}
    cl = np.array([r["c"]["season"] * 100 + r["c"]["week"] for r in rows]); season = np.array([r["c"]["season"] for r in rows])
    Ms = {}
    for rn, cut in rules.items():
        P = np.array([[int(round(G4.quantile(cut(r["earlier"]), q))) for q in grid] for r in rows], float)
        Wn = P > np.array([r["paid"] for r in rows])[:, None]
        M = np.where(Wn, np.array([r["real"] for r in rows])[:, None] - P, 0.0)
        Ms[rn] = (P, Wn, M)
        res["by_rule"][rn] = [{"q": q, "win": round(float(Wn[:, i].mean()), 3), "price": round(float(P[:, i].mean()), 1),
                               "faab": float((P[:, i] * Wn[:, i]).sum()), "surplus": round(float(M[:, i].sum()), 0)} for i, q in enumerate(grid)]
    P, Wn, M = Ms["all"]
    print("GFI priced", n, "of", len(cc), {k: res[k] for k in ("mean_real", "median_real", "mean_paid", "contested")})
    for x in res["by_rule"]["all"]:
        print("   q", x)
    # (a) the surplus optimum and the win rate it buys
    for tag, today in (("bid", 0.75), ("chase", 0.9)):
        r = D.readings(M, cl, season, grid, today)
        pi = grid.index(r["proposed"]) if r["proposed"] in grid else int(np.argmin(np.abs(np.asarray(grid) - r["proposed"])))
        r["win_at_proposed"] = round(float(Wn[:, pi].mean()), 3)
        r["win_at_today"] = round(float(Wn[:, grid.index(today)].mean()), 3)
        res["surplus_" + tag] = r
        print("GFI surplus v", today, D.brief(r), "win at proposed", r["win_at_proposed"], "today", r["win_at_today"])
    res["cells"] = {}
    for cname, k in (("RB", np.array([r["g"] == "RB" for r in rows])), ("WR_TE", np.array([r["g"] != "RB" for r in rows])),
                     ("era_2023_24", season <= 2024), ("era_2025_26", season >= 2025),
                     ("contested", np.array([r["contested"] for r in rows]))):
        if k.sum() >= 8:
            res["cells"][cname] = D.interaction(M, cl, k, grid) | {
                "win_at_0.75": round(float(Wn[k, grid.index(0.75)].mean()), 3), "win_at_0.9": round(float(Wn[k, grid.index(0.9)].mean()), 3),
                "mean_real": round(float(np.mean([r["real"] for r, kk in zip(rows, k) if kk])), 1)}
            print("   cell", cname, res["cells"][cname])
    # what a win must be worth to pay for each step up (marginal cost of one more win), all-history rule
    steps = []
    for i in range(1, len(grid)):
        dw = int(Wn[:, i].sum() - Wn[:, i - 1].sum()); df = float((P[:, i] * Wn[:, i]).sum() - (P[:, i - 1] * Wn[:, i - 1]).sum())
        steps.append({"to": grid[i], "extra_wins": dw, "extra_faab": df, "cost_per_extra_win": round(df / dw, 1) if dw > 0 else None})
    res["marginal"] = steps
    # (c) the quantile that does what the name says, walk-forward: smallest q whose price won X% of the claims before
    rng = np.random.default_rng(31)
    names = {}
    for X in (0.75, 0.9):
        def q_for(idx, rn="all"):
            w = Ms[rn][1][idx].mean(0)
            ok = [q for q, x in zip(grid, w) if x >= X]
            return ok[0] if ok else 1.0
        allq = q_for(np.arange(n))
        bs = [q_for(rng.integers(0, n, n)) for _ in range(1000)]
        picks = {}
        for S in sorted(set(season.tolist()))[1:]:
            tr = np.where(season < S)[0]
            if len(tr) >= 8:
                qq = q_for(tr)
                te = np.where(season == S)[0]
                gi = grid.index(qq) if qq in grid else len(grid) - 1
                picks[int(S)] = {"q": qq, "won_in_season": round(float(Wn[te, gi].mean()), 3), "n": int(len(te))}
        names[str(X)] = {"q": allq, "ci68": [float(np.percentile(bs, 16)), float(np.percentile(bs, 84))],
                         "ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))], "walk_forward": picks,
                         "by_rule": {rn: q_for(np.arange(n), rn) for rn in rules}}
        # (b) the cheapest rule that wins X
        cheapest = {}
        for rn in rules:
            Pr, Wr, _ = Ms[rn]
            ok = [(float((Pr[:, i] * Wr[:, i]).sum()), q, round(float(Wr[:, i].mean()), 3)) for i, q in enumerate(grid) if Wr[:, i].mean() >= X]
            cheapest[rn] = min(ok) if ok else None
        names[str(X)]["cheapest_faab_q_win"] = cheapest
        print("GFI wins", X, names[str(X)])
    res["to_win"] = names
    # the named quantiles (0.80 wins 3 in 4, 0.95 wins 9 in 10) against today's on the realised surplus
    for q_new, q_old in ((names["0.75"]["q"], 0.75), (names["0.9"]["q"], 0.9)):
        if q_new in grid:
            d = M[:, grid.index(q_new)] - M[:, grid.index(q_old)]
            t_, se, z = D.tot_se(d, cl)
            k = season == 2026
            t26, se26, z26 = D.tot_se(d[k], cl[k])
            k2 = season >= 2025
            t25, se25, z25 = D.tot_se(d[k2], cl[k2])
            res.setdefault("named_sound", {})[str(q_old)] = {"q": q_new, "d": round(t_, 1), "z": z and round(z, 2), "d_2026": round(t26, 1),
                                                           "z_2026": z26 and round(z26, 2), "z_2025_26": z25 and round(z25, 2),
                                                           "win_2026_new": round(float(Wn[k, grid.index(q_new)].mean()), 3),
                                                           "win_2026_old": round(float(Wn[k, grid.index(q_old)].mean()), 3)}
    print("GFI named sound", res.get("named_sound"))
    out["go_for_it"] = res


def main(pad: Path):
    D_ = json.loads((pad / "r2" / "seats.json").read_text())
    seats = D_["seats"]
    skill = [s for s in seats if s["pos"] in SKILL]
    out = {"control": {"ladder_mismatch": sum(1 for s in skill if ladder(s) != s["ours"]),
                       "need_seats_changed_by_tuning": sum(1 for s in skill if s["need"] and ladder(s) != s["ours"]),
                       "class_mismatch": sum(1 for s in skill if soon_class(s) != s["class"]), "skill": len(skill)}}
    print("control", out["control"])
    now = [s for s in skill if s["need"] or s["class"] == "starter now"]
    later = [s for s in skill if not s["need"] and s["class"] != "starter now"]
    soon = [s for s in later if s["class"] == "starter soon"]
    print("seats now/need", len(now), "later", len(later), "soon", len(soon))
    rung("LADDER_Q", now, QGRID, lambda s, g: ladder(s, q=g), 0.75, out)
    rung("NO_RUSH", soon, MGRID, lambda s, g: ladder(s, m=g), 1.1, out, cells=False)
    rung("SOON_P", later, PGRID, lambda s, g: ladder(s, cls=soon_class(s, P=g)), 0.5, out)
    rung("SOON_GAIN", later, SGRID, lambda s, g: ladder(s, cls=soon_class(s, Gn=g)), 1.0, out)
    rung("MIN_START_GAIN", skill, GGRID, lambda s, g: ladder(s, cls=soon_class(s, g=g)), 0.3, out)
    qd = out["LADDER_Q"]["proposed"]
    rung("MIN_START_GAIN_at_derived_q", skill, GGRID, lambda s, g: ladder(s, q=qd, cls=soon_class(s, g=g)), 0.3, out, cells=False)
    rung("SOON_P_at_derived_q", later, PGRID, lambda s, g: ladder(s, q=qd, cls=soon_class(s, P=g)), 0.5, out, cells=False)
    # joint P x G on the realised objective
    win = [s for s in later if s["won"] and s.get("real") is not None]
    joint = {(P, Gn): sum(surplus_real(ladder(s, cls=soon_class(s, P=P, Gn=Gn)), s) for s in win) for P in PGRID for Gn in SGRID}
    best = max(joint, key=lambda k: (joint[k], -abs(k[0] - 0.5) - abs(k[1] - 1.0)))
    out["soon_joint"] = {"best": list(best), "best_surplus": round(joint[best], 1), "today_surplus": round(joint[(0.5, 1.0)], 1),
                         "soon_seats_by_P": {str(P): sum(1 for s in later if soon_class(s, P=P) == "starter soon") for P in PGRID}}
    print("SOON joint", out["soon_joint"])
    go_for_it(D_, seats, out)
    (pad / "r2" / "bids.json").write_text(json.dumps(out, indent=1, default=float))
    print("wrote")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
