"""Late-round breakouts: free signals for the keeper prospect model (offline; numpy).
Research queue, 28 Nov 2026 (owner: the prospect model leans on draft capital and misses players
like Puka Nacua, a 5th-round pick in 2023).

    python scripts/prospect_eval.py        # writes reports/prospect_eval.json (+ tables on stdout)

Rows are keepers_fit.prospect_rows: RB/WR/TE in their first or second NFL season s (any games) ->
Weeks 1-14 points in s+1. Each candidate adds one group of inputs, all known at the end of season s
(keeper time), to the current prospect features (keepers.PROSPECT_FEATURES):
  usage     offensive snap share: his first 4 team games as a rookie (Weeks 1-4), the season, the
            last 4; opportunity share (targets + carries over the team's) for the season and last 4
  eff       points per opportunity in s (shrunk 20 opportunities toward the position mean)
  combine   nflverse combine: weight-adjusted speed (wt x 200 / forty^4), height, a missing flag
  landing   team dropbacks a game against the league in s (pass volume)
College production (dominator rating, breakout age, yards per route run): no free player-level
source reachable here. collegefootballdata.com needs a key and its host is blocked; sportsdataverse's
cfbfastR play-by-play CSVs download (~450 MB a season) but would need aggregating by player and a
name match; not used. Route share isn't published point-in-time (nflverse participation).

Graded held out (each target season predicted from a fit on earlier target seasons only), 2022-25
targets (2020-24 seasons; the 2025 season -> 2026 target is partial, Weeks 1-11, and reported apart):
  - error in expected points above replacement (keepers.expected_par), the unit keeper value uses,
    paired per row against the current prospect model (SE over players);
  - late-round rows (pick 101+ or undrafted): AUC of the projection for a hit (next season above
    replacement) against a miss, and each hit's rank among his class.
"""
from __future__ import annotations

import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import keepers as K  # noqa: E402
import keepers_fit as KF  # noqa: E402
from sources import CACHE, ROOT, nflverse_team  # noqa: E402

OUT = ROOT / "reports" / "prospect_eval.json"
TARGETS = [2022, 2023, 2024, 2025]
LATE_PICK = 100
GROUPS = {
    "usage": ["snap_w14", "snap_s", "snap_l4", "osh_s", "osh_l4"],
    "eff": ["ppo"],
    "combine": ["speed", "height", "no_combine"],
    "landing": ["team_db"],
}
PPO_PRIOR = {"RB": 0.8, "WR": 1.7, "TE": 1.5}


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def load_ids():
    sl2g, g2pfr, g2pick, names = {}, {}, {}, {}
    with (CACHE / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            g = r.get("gsis_id")
            if r.get("sleeper_id") not in (None, "", "NA") and g not in (None, "", "NA"):
                sl2g[r["sleeper_id"]] = g
                names[r["sleeper_id"]] = r.get("name")
            if g not in (None, "", "NA") and r.get("pfr_id") not in (None, "", "NA"):
                g2pfr[g] = r["pfr_id"]
    return sl2g, g2pfr, names


def load_combine():
    out = {}
    p = CACHE / "combine.csv"
    if not p.exists():
        return out
    with p.open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("pfr_id") in (None, "", "NA"):
                continue
            ht = r.get("ht") or ""
            h = None
            if "-" in ht:
                a, b = ht.split("-")[:2]
                h = _f(a) * 12 + _f(b) if _f(a) is not None and _f(b) is not None else None
            out[r["pfr_id"]] = {"wt": _f(r.get("wt")), "forty": _f(r.get("forty")), "ht": h}
    return out


class Usage:
    """Per player-season usage from nflverse weekly stats and snap counts (own_model.History)."""

    def __init__(self):
        import own_model_eval as E
        self.h = E.history_from_cache()
        lg = defaultdict(list)
        for (t, s, w), tw in self.h.team_week.items():
            if tw.get("played"):
                lg[s].append(tw.get("db", 0.0))
        self.lg_db = {s: sum(v) / len(v) for s, v in lg.items() if v}

    def features(self, g: str | None, s: int, rookie_year: int | None, pos: str) -> dict:
        h = self.h
        gm = [(k, x) for k, x in h.games.get(g or "", []) if k[0] == s]
        out = {k: 0.0 for k in ("snap_w14", "snap_s", "snap_l4", "osh_s", "osh_l4", "ppo", "team_db")}
        if not gm:
            out["ppo"] = PPO_PRIOR.get(pos, 1.5)
            return out

        def snap(k):
            return (h.extra.get((g, k[0], k[1])) or {}).get("snap")

        def osh(rows):
            me = sum(x["tgt"] + x["car"] for _, x in rows)
            tm = sum(h.team_week[(x["team"], k[0], k[1])].get("tgt", 0.0)
                     + h.team_week[(x["team"], k[0], k[1])].get("rb_car", 0.0) for k, x in rows)
            return me / tm if tm else 0.0
        sn = [snap(k) for k, _ in gm]
        sn = [v for v in sn if v is not None]
        out["snap_s"] = sum(sn) / len(sn) if sn else 0.0
        sl = [snap(k) for k, _ in gm[-4:]]
        sl = [v for v in sl if v is not None]
        out["snap_l4"] = sum(sl) / len(sl) if sl else 0.0
        # Weeks 1-4 of his rookie season (his team's first four games; 0 when he didn't play them)
        ry = rookie_year if rookie_year is not None else s
        team = gm[0][1]["team"] if ry == s else None
        rg = [(k, x) for k, x in h.games.get(g or "", []) if k[0] == ry]
        if rg:
            team = rg[0][1]["team"]
            first4 = set(h.team_games.get((team, ry), [])[:4])
            vals = [(snap(k) or 0.0) for k, _ in rg if k[1] in first4]
            out["snap_w14"] = sum(vals) / 4.0
        out["osh_s"], out["osh_l4"] = osh(gm), osh(gm[-4:])
        opp = sum(x["tgt"] + x["car"] for _, x in gm)
        pts = sum(x["pts"] for _, x in gm)
        out["ppo"] = (pts + 20 * PPO_PRIOR.get(pos, 1.5)) / (opp + 20)
        team = max((x["team"] for _, x in gm), key=[x["team"] for _, x in gm].count)
        dbs = [h.team_week[(team, s, w)].get("db", 0.0) for w in h.team_games.get((team, s), [])
               if h.team_week.get((team, s, w), {}).get("played")]
        out["team_db"] = (sum(dbs) / len(dbs)) / self.lg_db.get(s, 38.0) - 1.0 if dbs else 0.0
        return out


def build_rows():
    from own_model import load_draft
    scoring = KF.SF.sim_scoring()
    players = KF.SF.sleeper_players()
    sl2g, g2pfr, names = load_ids()
    dg = load_draft(CACHE / "db_playerids.csv")
    draft = {sid: dg[g] for sid, g in sl2g.items() if g in dg}
    last = {s: (17 if s < 2021 else 18) for s in KF.SEASONS}
    last[2026] = 11
    tables = KF.young_tables(KF.SEASONS, scoring, players, last)
    tppg = KF.team_ppg(CACHE / "games.csv")
    rows = KF.prospect_rows(tables, players, draft, tppg)
    comb = load_combine()
    U = Usage()
    for r in rows:
        g = sl2g.get(r["pid"])
        yr, ovr = draft.get(r["pid"], (None, None))
        r.update(U.features(g, r["season"], yr, r["pos"]))
        c = comb.get(g2pfr.get(g or "", ""), {})
        if c.get("wt") and c.get("forty"):
            r["speed"], r["no_combine"] = c["wt"] * 200 / c["forty"] ** 4, 0.0
        else:
            r["speed"], r["no_combine"] = None, 1.0
        r["height"] = c.get("ht")
        r["pick"] = ovr
        r["name"] = names.get(r["pid"]) or (players.get(r["pid"]) or {}).get("full_name")
        if r["target"] == 2026:   # partial: Weeks 1-11 of 14
            r["y"] = r["y"] * 14 / 11
    # missing combine values: the position mean of known ones (flagged by no_combine)
    for pos in K.PROSPECT_POS:
        for k in ("speed", "height"):
            vals = [r[k] for r in rows if r["pos"] == pos and r.get(k) is not None]
            mu = sum(vals) / len(vals) if vals else 0.0
            for r in rows:
                if r["pos"] == pos and r.get(k) is None:
                    r[k] = mu
    return rows


def fit(rows, target_before, feats):
    out = {}
    for pos in K.PROSPECT_POS:
        rs = [r for r in rows if r["pos"] == pos and r["target"] < target_before]
        if len(rs) < 40:
            continue
        latest = max(r["target"] for r in rs)
        cnt = defaultdict(int)
        for r in rs:
            cnt[r["target"]] += 1
        w = np.array([K.season_share(r["target"], latest + 1) / cnt[r["target"]] for r in rs])
        X = np.array([[1.0] + [r[k] for k in feats] for r in rs])
        y = np.array([r["y"] for r in rs])
        sd_x = X[:, 1:].std(axis=0) + 1e-9
        lam = np.diag([0.0] + list(sd_x ** 2)) * w.sum() * 0.5    # as keepers_fit.fit_prospect
        beta = np.linalg.solve(X.T @ (X * w[:, None]) + lam, X.T @ (w * y))
        res = y - X @ beta
        out[pos] = {"beta": beta, "feats": feats, "sd": float(np.sqrt(np.sum(w * res ** 2) / w.sum()))}
    return out


def predict(m, r):
    mu = m["beta"][0] + sum(b * r[k] for b, k in zip(m["beta"][1:], m["feats"]))
    return max(float(mu), 0.0), m["sd"]


def auc(scores, labels):
    pos = [s for s, l in zip(scores, labels) if l]
    neg = [s for s, l in zip(scores, labels) if not l]
    if not pos or not neg:
        return None
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


def evaluate(rows, feats_by_name, targets=TARGETS, positions=K.PROSPECT_POS):
    repl = K.load_params().get("replacement") or {}
    preds = {n: {} for n in feats_by_name}
    for t in targets + [2026]:
        for n, feats in feats_by_name.items():
            m = fit(rows, t, feats)
            for i, r in enumerate(rows):
                if r["target"] == t and r["pos"] in m and r["pos"] in positions:
                    p, sd = predict(m[r["pos"]], r)
                    rp = repl.get(r["pos"], 0.0)
                    preds[n][i] = {"proj": p, "par": K.expected_par(p - rp, sd)}
    out = {}
    base = "current"
    for n in feats_by_name:
        res = {}
        for label, keep in (("all", lambda r: r["target"] in targets),
                            ("late", lambda r: r["target"] in targets and (r["pick"] is None or r["pick"] > LATE_PICK)),
                            ("2026 (partial)", lambda r: r["target"] == 2026)):
            for pos in positions + ("ALL",):
                idx = [i for i in preds[n] if keep(rows[i]) and i in preds[base] and (pos == "ALL" or rows[i]["pos"] == pos)]
                if not idx:
                    continue
                ypar = [max(rows[i]["y"] - repl.get(rows[i]["pos"], 0.0), 0.0) for i in idx]
                ea = np.array([abs(preds[base][i]["par"] - y) for i, y in zip(idx, ypar)])
                eb = np.array([abs(preds[n][i]["par"] - y) for i, y in zip(idx, ypar)])
                d = ea - eb
                se = float(d.std(ddof=1) / math.sqrt(len(d))) if len(d) > 1 else None
                hits = [y > 0 for y in ypar]
                cell = {"n": len(idx), "par_err": round(float(eb.mean()), 3), "par_err_current": round(float(ea.mean()), 3),
                        "gain": round(float(d.mean()), 3), "se": None if se is None else round(se, 3),
                        "z": round(float(d.mean()) / se, 2) if se else None,
                        "pct": round(float(d.mean() / ea.mean()), 4) if ea.mean() else None,
                        "hits": int(sum(hits)), "auc": None if label == "2026 (partial)" else
                        (lambda a: None if a is None else round(a, 3))(auc([preds[n][i]["proj"] for i in idx], hits))}
                if label == "all" and pos != "ALL":
                    cell["by_target"] = {}
                    for t in targets:
                        k = [j for j, i in enumerate(idx) if rows[i]["target"] == t]
                        if k:
                            dd = d[k]
                            s2 = float(dd.std(ddof=1) / math.sqrt(len(dd))) if len(dd) > 1 else None
                            cell["by_target"][t] = {"n": len(k), "gain": round(float(dd.mean()), 3),
                                                    "z": round(float(dd.mean()) / s2, 2) if s2 else None}
                res.setdefault(label, {})[pos] = cell
        out[n] = res
    return out, preds


def verdict(cell_all: dict, cell_late: dict, cell_cur: dict, sound: bool) -> dict:
    """The two paths, on above-replacement error (rows are players, SE over players):
    2-SE: pooled gain > 2 SE and >= 0.5% of the error, wins or ties (z >= -1) in 3 of 4 held-out
    seasons, not worse (z >= -1) on the partial 2026 target; sound: pooled, 2026 and late-round
    z all >= -1."""
    bt = cell_all.get("by_target") or {}
    wins = sum(1 for v in bt.values() if v.get("z") is not None and v["z"] >= -1)
    z, pct = cell_all.get("z"), cell_all.get("pct") or 0.0
    zc = (cell_cur or {}).get("z")
    two = z is not None and z > 2 and pct >= 0.005 and wins >= 3 and (zc is None or zc >= -1)
    snd = sound and all(x is not None and x >= -1 for x in (z, (cell_late or {}).get("z"), zc))
    return {"adopt": two or snd, "path": "2-SE" if two else ("sound" if snd else None), "wins_or_ties": wins}


def main():
    rows = build_rows()
    cur = list(K.PROSPECT_FEATURES)
    cands = {"current": cur}
    for g, fs in GROUPS.items():
        cands[f"+{g}"] = cur + fs
    cands["+usage+eff"] = cur + GROUPS["usage"] + GROUPS["eff"]
    cands["+all"] = cur + [f for fs in GROUPS.values() for f in fs]
    cands["+snap_w14"] = cur + ["snap_w14"]
    cands["+osh"] = cur + ["osh_s", "osh_l4"]
    res, preds = evaluate(rows, cands)
    sound = {"+usage", "+snap_w14", "+osh", "+usage+eff"}   # early role is real: usage persists (own_model.md)
    verdicts = {}
    print(f"{len(rows)} rows; late-round (pick {LATE_PICK}+ or undrafted) rows in 2022-25 targets: "
          f"{sum(1 for r in rows if r['target'] in TARGETS and (r['pick'] is None or r['pick'] > LATE_PICK))}")
    print("variant      | pos | par err (current) | gain % (z) | late gain % (z) | late AUC (current) | 2026 partial % (z) | adopt")
    for n, r in res.items():
        for pos in K.PROSPECT_POS:
            a, l, c = r["all"].get(pos, {}), r["late"].get(pos, {}), r["2026 (partial)"].get(pos, {})
            v = verdict(a, l, c, n in sound) if n != "current" else {"adopt": False, "path": None}
            verdicts.setdefault(n, {})[pos] = v
            la = res["current"]["late"].get(pos, {}).get("auc")
            print(f"{n:12s} | {pos:3s} | {a.get('par_err')} ({a.get('par_err_current')}) | {100 * (a.get('pct') or 0):+.1f}% ({a.get('z')}) | "
                  f"{100 * (l.get('pct') or 0):+.1f}% ({l.get('z')}) | {l.get('auc')} ({la}) | "
                  f"{100 * (c.get('pct') or 0):+.1f}% ({c.get('z')}) | {v['path'] or 'no'}")
    # case studies: late-round hits, current vs +usage (rank within his position-target class)
    cases = []
    for name in ("+osh", "+usage"):
        for i, r in enumerate(rows):
            if r["target"] not in TARGETS or not (r["pick"] is None or r["pick"] > LATE_PICK):
                continue
            rp = (K.load_params().get("replacement") or {}).get(r["pos"], 0.0)
            if r["y"] - rp <= 0 or i not in preds[name]:
                continue
            cls = [j for j in preds[name] if rows[j]["target"] == r["target"] and rows[j]["pos"] == r["pos"]]
            rk = lambda m: 1 + sum(1 for j in cls if preds[m][j]["proj"] > preds[m][i]["proj"])  # noqa: E731
            cases.append({"model": name, "name": r["name"], "pos": r["pos"], "season": r["season"], "pick": r["pick"],
                          "y": round(r["y"], 1), "current": round(preds["current"][i]["proj"], 1),
                          "new": round(preds[name][i]["proj"], 1), "rank_current": rk("current"), "rank_new": rk(name),
                          "class": len(cls), "snap_w14": round(r["snap_w14"], 2), "osh_s": round(r["osh_s"], 3)})
    out = {"rows": len(rows), "groups": GROUPS, "results": res, "verdicts": verdicts, "late_hits": cases}
    OUT.write_text(json.dumps(out, indent=1, default=float))
    for c in cases:
        if c["model"] == "+osh":
            print(f"  hit {c['name']} {c['pos']} {c['season']} pick {c['pick']}: next {c['y']} | current {c['current']} "
                  f"(rank {c['rank_current']}/{c['class']}) -> +osh {c['new']} (rank {c['rank_new']}) opp share {c['osh_s']}")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
