"""Do shares move more, and do the new games describe the offense better, after a play-caller change? (offline; numpy)
reports/research_coach_change.md.   python scripts/dev/coach_change/cc_describe.py

Events: lasting in-season offensive play-caller changes 2020-26 (no fill-ins, no returns from one), 3+ games before.
Placebo: every team-season with no in-season caller or head-coach change, split at the same game numbers as the real
events (each real event's game number on each clean team-season). Same-QB views: the passer with the most attempts
in each of the first post games is the one with the most attempts over the last 3 pre games.

  A  movement   total-variation distance between the team's target distribution (RB/WR/TE) before the split and
                over the first n games after; RB carries likewise; |pass rate| and points changes; whether the top
                wide receiver by targets changes
  B  weight     a player's target share in game n+1 after the split regressed on his share before and his share
                over the n games after (OLS, no other terms): the weight the new games deserve, events vs placebo.
SEs: bootstrap over events / placebo team-seasons (1,000 draws).
"""
from __future__ import annotations

import json
from collections import defaultdict

import numpy as np

import cc_common as CC

RNG = np.random.default_rng(14122026)
POS_OF = {}


def team_games(pw, played):
    out = {}
    for (s, w, t), rows in pw.items():
        g = played.get((s, w, t))
        if not g:
            continue
        tg = {r["pid"]: r["targets"] for r in rows if r["pos"] in ("RB", "WR", "TE") and r["targets"] > 0}
        for r in rows:
            POS_OF[r["pid"]] = r["pos"]
        car = {r["pid"]: r["carries"] for r in rows if r["pos"] == "RB" and r["carries"] > 0}
        wr = {r["pid"]: r["targets"] for r in rows if r["pos"] == "WR"}
        qb = {r["pid"]: r["attempts"] for r in rows if r["attempts"] > 0}
        db = sum(r["attempts"] + r["sacks_suffered"] for r in rows)
        run = sum(r["carries"] for r in rows)
        me = float(g["home_score"] if g["side"] == "home" else g["away_score"])
        out[(s, w, t)] = {"tg": tg, "car": car, "wr": wr, "qb": max(qb, key=qb.get) if qb else None, "db": db, "run": run,
                          "pts": me, "names": {r["pid"]: r["name"] for r in rows}}
    return out


def pool(gs, k):
    tot = defaultdict(float)
    for g in gs:
        for p, v in g[k].items():
            tot[p] += v
    n = sum(tot.values())
    return {p: v / n for p, v in tot.items()} if n else {}


def tv(a, b):
    return 0.5 * sum(abs(a.get(p, 0.0) - b.get(p, 0.0)) for p in set(a) | set(b))


def split_stats(seq, k, n_max=4):
    """seq: the team-season's games in order; split before index k. None when under 3 pre games or no post game."""
    pre, post = seq[:k], seq[k:]
    if len(pre) < 3 or not post:
        return None
    qb_pre = defaultdict(float)
    for g in pre[-3:]:
        qb_pre[g["qb"]] += 1
    qb0 = max(qb_pre, key=qb_pre.get)
    out = {"n_post": len(post), "A": {}, "B": {}}
    a_t, a_c = pool(pre, "tg"), pool(pre, "car")
    pr = lambda gs: sum(g["db"] for g in gs) / max(sum(g["db"] + g["run"] for g in gs), 1)  # noqa: E731
    top = lambda gs: (lambda d: max(sorted(d), key=d.get) if d else None)(pool(gs, "wr"))  # noqa: E731
    for n in range(1, n_max + 1):
        if len(post) < n:
            break
        po = post[:n]
        out["A"][n] = {"tv_tgt": tv(a_t, pool(po, "tg")), "tv_car": tv(a_c, pool(po, "car")),
                       "d_pass": abs(pr(po) - pr(pre)), "d_pts": np.mean([g["pts"] for g in po]) - np.mean([g["pts"] for g in pre]),
                       "top_wr_changed": float(top(po) != top(pre)), "same_qb": all(g["qb"] == qb0 for g in po)}
        if len(post) > n:
            nxt = post[n]
            b_t, y = pool(po, "tg"), pool([nxt], "tg")
            ps = [p for p in set(a_t) | set(b_t) if max(a_t.get(p, 0), b_t.get(p, 0)) >= 0.05]
            out["B"][n] = {"rows": [(a_t.get(p, 0.0), b_t.get(p, 0.0), y.get(p, 0.0), POS_OF.get(p)) for p in ps],
                           "same_qb": all(g["qb"] == qb0 for g in po + [nxt])}
    return out


def boot(units, fn, draws=1000):
    """fn(list of units) -> float; (estimate, SE) by bootstrap over units."""
    est = fn(units)
    idx = RNG.integers(0, len(units), (draws, len(units)))
    vals = [fn([units[j] for j in row]) for row in idx]
    vals = [v for v in vals if v is not None and not np.isnan(v)]
    return est, float(np.std(vals))


def weight_fit(units, n, same_qb, pos=None):
    rows = [r for u in units if n in u["B"] and (u["B"][n]["same_qb"] or not same_qb) for r in u["B"][n]["rows"]
            if pos is None or r[3] == pos]
    if len(rows) < 20:
        return None
    X = np.array([[1.0, r[0], r[1]] for r in rows])
    y = np.array([r[2] for r in rows])
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    return beta


def main():
    R = CC.Regimes()
    tgm = team_games(CC.player_weeks(), R.played)
    seqs = {}
    for (s, t), v in R.seq.items():
        if s >= CC.FIRST:
            seqs[(s, t)] = [(w, tgm[(s, w, t)]) for w, _ in v if (s, w, t) in tgm]
    ev_opc = [e for e in R.events("opc") if not e["reverted"] and not e["back"]]
    ev_hc_only = [e for e in R.events("hc") if not e["with_opc"]]
    dirty = {(e["season"], e["team"]) for e in R.events("opc") + R.events("hc")}
    clean = [k for k in seqs if k not in dirty]

    def units_of(events):
        out = []
        for e in events:
            seq = seqs[(e["season"], e["team"])]
            k = next(i for i, (w, _) in enumerate(seq) if w == e["week"])
            st = split_stats([g for _, g in seq], k)
            if st:
                st["id"] = (e["season"], e["team"], e["week"])
                out.append(st)
        return out
    U = {"caller change": units_of(ev_opc), "caller change, same head coach": units_of([e for e in ev_opc if not e["with_hc"]]),
         "head coach only (same caller)": units_of(ev_hc_only)}
    ks = sorted({next(i for i, (w, _) in enumerate(seqs[(e["season"], e["team"])]) if w == e["week"]) for e in ev_opc})
    plc = []
    for key in clean:
        for k in ks:
            st = split_stats([g for _, g in seqs[key]], k)
            if st:
                st["id"] = key + (k,)
                plc.append(st)
    U["placebo (no change)"] = plc
    res = {"n": {k: len(v) for k, v in U.items()}, "A": {}, "B": {}}
    print("units:", res["n"], "| placebo team-seasons:", len(clean), "| split points:", ks)
    for same in (False, True):
        tag = "same QB" if same else "all"
        for n in (1, 2, 4):
            for name, units in U.items():
                us = [u for u in units if n in u["A"] and (u["A"][n]["same_qb"] or not same)]
                if len(us) < 5:
                    continue
                row = {"units": len(us)}
                for m in ("tv_tgt", "tv_car", "d_pass", "d_pts", "top_wr_changed"):
                    row[m] = boot(us, lambda xs, m=m: float(np.mean([x["A"][n][m] for x in xs])))
                row["abs_d_pts"] = boot(us, lambda xs: float(np.mean([abs(x["A"][n]["d_pts"]) for x in xs])))
                res["A"][f"{tag}|n {n}|{name}"] = row
                print(f"A {tag:7s} first {n} | {name:32s} units {len(us):4d} | " + " ".join(
                    f"{m} {v[0]:+.3f}±{v[1]:.3f}" for m, v in row.items() if m != "units"))
        for n in (1, 2, 3):
            for name, units in U.items():
                us = [u for u in units if n in u["B"]]
                b = weight_fit(us, n, same)
                if b is None:
                    continue
                est = {}
                for j, lab in ((1, "w_pre"), (2, "w_post")):
                    est[lab] = boot(us, lambda xs, j=j: (lambda bb: np.nan if bb is None else float(bb[j]))(weight_fit(xs, n, same)), 400)
                est["post_frac"] = boot(us, lambda xs: (lambda bb: np.nan if bb is None else float(bb[2] / (bb[1] + bb[2])))(weight_fit(xs, n, same)), 400)
                nu = sum(1 for u in us if u["B"][n]["same_qb"] or not same)
                res["B"][f"{tag}|n {n}|{name}"] = dict(est, units=nu)
                print(f"B {tag:7s} after {n} | {name:32s} units {nu:4d} | " + " ".join(
                    f"{m} {v[0]:.3f}±{v[1]:.3f}" for m, v in est.items()))
    for pos in ("WR", "TE", "RB"):
        for n in (1, 2, 3):
            for name in ("caller change", "head coach only (same caller)", "placebo (no change)"):
                us = [u for u in U[name] if n in u["B"]]
                if weight_fit(us, n, False, pos) is None:
                    continue
                pf = boot(us, lambda xs: (lambda bb: np.nan if bb is None else float(bb[2] / (bb[1] + bb[2])))(weight_fit(xs, n, False, pos)), 400)
                res["B"][f"{pos}|n {n}|{name}"] = {"post_frac": pf, "units": len(us)}
                print(f"B {pos} after {n} | {name:32s} units {len(us):4d} | post_frac {pf[0]:.3f}±{pf[1]:.3f}")
    (CC.WORK / "describe.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
