"""python scripts/research_keeper_fewgames.py OUTDIR (numpy, offline): the few-game carryover check
behind keepers.carry_ppg (reports/research_keeper_fewgames.md).

Few-game carryover: rolling-origin held-out check of keepers.project variants.
Rows: QB/RB/WR/TE with 1+ games by week CUT of season s (fantasy-relevant ppg), target Weeks 1-14 of s+1.
Carryover fitted (keepers_fit.fit_carryover, 4+ games full seasons) on targets < s+1."""
import sys, json, math, pickle, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import keepers_fit as KF, keepers as K, sim_fit as SF
from collections import defaultdict

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
scoring = SF.sim_scoring(); players = SF.sleeper_players()
P = K.load_params(); REPL = P["replacement"]
pk = os.path.join(OUT, "tables.pkl")
if os.path.exists(pk):
    full, cut = pickle.load(open(pk, "rb"))
else:
    full = {s: KF.season_table(s, 17 if s < 2021 else 18, scoring, players) for s in range(2020, 2026)}
    cut = {(s, c): KF.season_table(s, c, scoring, players) for s in range(2020, 2025) for c in (6, 9, 13)}
    pickle.dump((full, cut), open(pk, "wb"))
pk2 = os.path.join(OUT, "t2026.pkl")
if os.path.exists(pk2):
    t26, cut25 = pickle.load(open(pk2, "rb"))
else:
    t26 = KF.season_table(2026, 13, scoring, players)   # partial target: Weeks 1-13 of 2026
    cut25 = {c: KF.season_table(2025, c, scoring, players) for c in (6, 9, 13)}
    pickle.dump((t26, cut25), open(pk2, "wb"))
cut.update({(2025, c): v for c, v in cut25.items()})
pairs = KF.pairs(full, players)


rows = []
fits = {}
for s in range(2020, 2026):
    t = s + 1
    if t not in fits:
        fits[t] = KF.fit_carryover(pairs, t) if t > 2021 else None
    for c in (6, 9, 13, "full"):
        tab = full[s] if c == "full" else cut[(s, c)]
        for pid, x in tab.items():
            pos = x["pos"]
            if pos not in ("QB", "RB", "WR", "TE") or x["games"] < 1 or x["ppg"] < K.RELEVANT_PPG[pos]:
                continue
            y = (t26 if t == 2026 else full.get(t, {})).get(pid, {}).get("pts14", 0.0)
            age = KF.age_at(players, pid, t)
            rows.append(dict(s=s, t=t, cut=c, pid=pid, pos=pos, g=x["games"], ppg=x["ppg"], age=age, y=y))


def raw_project(pos, ppg, games, age, params):
    """keepers.project before the few-game rule (raw points a game)."""
    m = params["carryover"][pos]
    a = 0.0 if age is None else age - 27.0
    mean = m["alpha"] + m["beta"] * ppg + m["gamma_age"] * a + m["delta_games"] * min(games, 17) / 17
    return max(mean, 0.0), m["sd"]


def proj(r, v, params):
    g, ppg = r["g"], r["ppg"]
    pts = ppg * g
    if v == "min4":   # the adopted rule, as the runtime has it
        return K.project(r["pos"], ppg, g, r["age"], params)
    if v == "base":
        q = ppg
    elif v == "min6":
        q = pts / max(g, 6)
    elif v == "repl4":   # missing games below 4 at replacement level a game (replacement / 14)
        q = (pts + max(4 - g, 0) * REPL[r["pos"]] / 14) / max(g, 4)
    return raw_project(r["pos"], q, g, r["age"], params)


VS = ["base", "min4", "min6", "repl4"]


def evaluate(params_for, label):
    res = []
    for r in rows:
        prm = params_for(r)
        if prm is None or r["pos"] not in prm["carryover"]:
            continue
        rp = REPL[r["pos"]]
        ypar = max(r["y"] - rp, 0.0)
        e = {}
        for v in VS:
            mu, sd = proj(r, v, prm)
            e[v] = (mu, K.expected_par(mu - rp, sd))
        res.append((r, ypar, e))
    return res


def summ(res, filt, a="base", b="min4", unit="par"):
    xs = [(r, yp, e) for r, yp, e in res if filt(r)]
    if not xs:
        return None
    i = 1 if unit == "par" else 0
    ys = [(yp if unit == "par" else r["y"]) for r, yp, e in xs]
    ea = [abs(e[a][i] - y) for (r, yp, e), y in zip(xs, ys)]
    eb = [abs(e[b][i] - y) for (r, yp, e), y in zip(xs, ys)]
    n = len(xs)
    mean_d = (sum(ea) - sum(eb)) / n
    # cluster-robust: sum over clusters of (sum_i (d_i - mean))^2
    cs = defaultdict(lambda: [0.0, 0])
    for (r, yp, e), x1, x2 in zip(xs, ea, eb):
        cs[r["pid"]][0] += x1 - x2
        cs[r["pid"]][1] += 1
    var = sum((s_ - k * mean_d) ** 2 for s_, k in cs.values())
    se = math.sqrt(var) / n if var > 0 else 0.0
    ma, mb = sum(ea) / n, sum(eb) / n
    bias_a = sum(e[a][i] - y for (r, yp, e), y in zip(xs, ys)) / n
    bias_b = sum(e[b][i] - y for (r, yp, e), y in zip(xs, ys)) / n
    return dict(n=n, err_a=round(ma, 2), err_b=round(mb, 2), gain_pct=round(100 * (ma - mb) / ma, 2) if ma else 0,
                z=round((ma - mb) / se, 2) if se else None, bias_a=round(bias_a, 1), bias_b=round(bias_b, 1))


if __name__ == "__main__":
    out = {}
    # rolling origin: fit on targets < t (t >= 2022)
    roll = evaluate(lambda r: {"carryover": fits[r["t"]]} if fits.get(r["t"]) else None, "roll")
    today = evaluate(lambda r: P, "today")
    for name, res in (("rolling", roll), ("today", today)):
        o = out[name] = {}
        for b in ("min4", "min6", "repl4"):
            ob = o[b] = {}
            for unit in ("par", "pts"):
                u = ob[unit] = {}
                u["pooled"] = summ(res, lambda r: True, b=b, unit=unit)
                u["few1_3"] = summ(res, lambda r: r["g"] < 4, b=b, unit=unit)
                u["g4_5"] = summ(res, lambda r: 4 <= r["g"] < 6, b=b, unit=unit)
                u["g6p"] = summ(res, lambda r: r["g"] >= 6, b=b, unit=unit)
                for t in sorted({r["t"] for r, _, _ in res}):
                    u[f"t{t}"] = summ(res, lambda r, t=t: r["t"] == t, b=b, unit=unit)
                for c in (6, 9, 13, "full"):
                    u[f"cut{c}"] = summ(res, lambda r, c=c: r["cut"] == c, b=b, unit=unit)
                    u[f"cut{c}_few"] = summ(res, lambda r, c=c: r["cut"] == c and r["g"] < 4, b=b, unit=unit)
                for pos in ("QB", "RB", "WR", "TE"):
                    u[f"few_{pos}"] = summ(res, lambda r, pos=pos: r["pos"] == pos and r["g"] < 4, b=b, unit=unit)
    # reviewer repro: today's params, cut 13, RB/WR/TE
    rep = {}
    for lab, f in (("1-3", lambda r: r["g"] < 4), ("4-6", lambda r: 4 <= r["g"] <= 6), ("7+", lambda r: r["g"] >= 7),
                   ("1-3 proj150", lambda r: r["g"] < 4)):
        xs = [(r, yp, e) for r, yp, e in today if r["cut"] == 13 and r["t"] <= 2025 and r["pos"] != "QB" and f(r)]
        if lab == "1-3 proj150":
            xs = [x for x in xs if x[2]["base"][0] >= 150]
        n = len(xs)
        rep[lab] = dict(n=n, proj=round(sum(e["base"][0] for _, _, e in xs) / n, 1),
                        proj_min4=round(sum(e["min4"][0] for _, _, e in xs) / n, 1),
                        actual=round(sum(r["y"] for r, _, _ in xs) / n, 1),
                        par_pred=round(sum(e["base"][1] for _, _, e in xs) / n, 1),
                        par_pred_min4=round(sum(e["min4"][1] for _, _, e in xs) / n, 1),
                        par_real=round(sum(yp for _, yp, _ in xs) / n, 1),
                        par_mae=round(sum(abs(e["base"][1] - yp) for _, yp, e in xs) / n, 1),
                        par_mae_min4=round(sum(abs(e["min4"][1] - yp) for _, yp, e in xs) / n, 1))
    out["repro_cut13"] = rep
    json.dump(out, open(os.path.join(OUT, "held.json"), "w"), indent=1)
    print(json.dumps(rep, indent=1))
    for name in ("rolling", "today"):
        for b in ("min4", "min6", "repl4"):
            for unit in ("par", "pts"):
                u = out[name][b][unit]
                print(name, b, unit, {k: (v["n"], v["err_a"], v["err_b"], v["gain_pct"], v["z"], v["bias_a"], v["bias_b"]) for k, v in u.items() if v and k in ("pooled", "few1_3", "g4_5", "g6p")})
