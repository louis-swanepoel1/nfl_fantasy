"""Do team situations move player scoring beyond the projections? (offline; numpy OK)

For every matrix row 2020-2026 (packed history plus cached 2026 weeks), join
the player's team state and his opponent's before that week (team_state.py),
then three tests per candidate factor:

  bias      actual - projection (Sleeper's, and our volume model) for flagged
            vs other rows, played rows only, game-clustered SE
  dnp       healthy no-shows: share of rows projected 8+ by Sleeper, not on the
            injury report, who did not play
  accuracy  ridge on the matrix's factors with and without the candidate:
            leave-one-season-out on 2020-2025, then walk-forward on 2026
            weeks 2-10 (untouched). Paired |error| difference, game-clustered.
            Counts only if z > 2 and the gain is at least 0.5% of the error.

    python scripts/team_state_effects.py        # writes reports/team_state_effects.json
    python scripts/team_state_effects.py rest   # only the Weeks 17-18 resting check
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import matrix as M  # noqa: E402
import team_state as TS  # noqa: E402
from model import season_share  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402
from stats import cluster_mean, game_cluster, paired_diff  # noqa: E402
from team_state_eval import universe  # noqa: E402

CONFIRM = 2026
CONFIRM_WEEKS = range(2, 11)
MIN_GAIN = 0.005


def load_rows() -> list[dict]:
    rows = []
    for y in range(2020, CONFIRM):
        rows.extend(json.loads(gzip.decompress((ROOT / "data" / "training" / f"rows_{y}.json.gz").read_bytes())))
    for w in range(2, 12):
        p = CACHE / f"matrix_rows_{CONFIRM}_{w:02d}.json"
        if p.exists():
            rows.extend(json.loads(p.read_text()))
    return rows


def draft_years() -> dict[str, int]:
    out = {}
    with (CACHE / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r["sleeper_id"] not in ("", "NA") and r["draft_year"] not in ("", "NA"):
                out[r["sleeper_id"]] = int(float(r["draft_year"]))
    return out


def attach(rows, U):
    """Team and opponent state onto every row, plus the derived candidates."""
    opp, game = {}, {}
    for g in U.schedule:
        s, w = int(g["season"]), int(g["week"])
        opp[(s, w, g["home_team"])] = g["away_team"]; opp[(s, w, g["away_team"])] = g["home_team"]
        game[(s, w, g["home_team"])] = (g, True); game[(s, w, g["away_team"])] = (g, False)
    states, dy = {}, draft_years()
    # Second meeting of division rivals this season?
    met = defaultdict(int); rematch = {}
    for g in sorted(U.schedule, key=lambda g: (int(g["season"]), int(g["week"]))):
        k = (g["season"], tuple(sorted((g["home_team"], g["away_team"]))))
        rematch[(int(g["season"]), int(g["week"]), g["home_team"])] = met[k] > 0 and g["div_game"] == "1"
        rematch[(int(g["season"]), int(g["week"]), g["away_team"])] = met[k] > 0 and g["div_game"] == "1"
        met[k] += 1
    out = []
    for r in rows:
        s, w, t = r["season"], r["week"], r["team"]
        if (s, w) not in states:
            states[(s, w)] = TS.team_state(U, s, w)
        st = states[(s, w)]
        o = opp.get((s, w, t))
        if t not in st or o not in st:
            continue
        a, b = st[t], st[o]
        g, home = game[(s, w, t)]
        hour = int(g["gametime"].split(":")[0]) if g.get("gametime") else 13
        rookie = dy.get(str(r.get("sleeper_id")), 0) == s
        late = w >= 13
        x = dict(r)
        x.update({
            "cluster": game_cluster(s, w, t, o),
            "playoff_prob": a["playoff_prob"], "elim": float(a["eliminated"]),
            "elim_late": float(a["eliminated"] and late), "clinched_late": float(a["clinched"] and w >= 17),
            "rest_risk": float(a["seed_locked"] and w >= 17),
            "stakes": 4 * a["playoff_prob"] * (1 - a["playoff_prob"]) if w >= 12 else 0.0,
            "tank": a["tank_signal"], "draft_top5": a["top5_pick_prob"] if late else 0.0,
            "form": a["form"], "form_adj": a["form_adj"], "form_epa": a.get("form_epa") or 0.0,
            "rating": a["rating"], "opp_rating": b["rating"],
            "opp_form_adj": b["form_adj"], "opp_elim_late": float(b["eliminated"] and late),
            "opp_tank": b["tank_signal"], "opp_rest_risk": float(b["seed_locked"] and w >= 17),
            "coach_change": float(a["coach_change"]), "qb_change_recent": float(a["qb_change_recent"]),
            "qb_change": float(a["qb_change"]), "bother": float(a["bother"]),
            "rookie_lost": float(rookie and a["playoff_prob"] < 0.10 and w >= 10),
            "rookie_late": float(rookie and w >= 10),
            "ot_last": float(a["last_ot"]), "ot_short": float(a["last_ot"] and r.get("short_rest")),
            "west_early": float(not home and TS.TZ[t] <= -7 and TS.TZ.get(g["home_team"], -5) == -5 and hour < 14),
            "tz_travel": float(0 if home else abs(TS.TZ[t] - TS.TZ.get(g["home_team"], -5))),
            "div_rematch": float(rematch.get((s, w, t), False)),
            "late_cold": float(w >= 14 and r.get("cold")),
        })
        out.append(x)
    return out


CANDIDATES = ["playoff_prob", "elim", "elim_late", "clinched_late", "rest_risk", "stakes", "tank", "draft_top5",
              "form", "form_adj", "form_epa", "rating", "opp_rating", "opp_form_adj", "opp_elim_late", "opp_tank",
              "opp_rest_risk", "coach_change", "qb_change_recent", "qb_change", "bother", "rookie_lost",
              "rookie_late", "ot_last", "ot_short", "west_early", "tz_travel", "div_rematch", "late_cold"]
BINARY = {c for c in CANDIDATES if c not in ("playoff_prob", "stakes", "tank", "draft_top5", "form", "form_adj",
                                              "form_epa", "rating", "opp_rating", "opp_form_adj", "opp_tank",
                                              "tz_travel")}
GROUPS = {"skill": ("RB", "WR", "TE"), "QB": ("QB",), "K": ("K",), "DEF": ("DEF",)}
# Baselines: the full matrix factor set, and the projection the chosen design leans on
# (QB and TE use Sleeper's projection as is; K and DEF our own model as is).
SIMPLE = {"skill": ["sleeper"], "QB": ["sleeper"], "K": ["model"], "DEF": ["model"]}


# ---------------------------------------------------------------------------
def bias(rows, cand, proj):
    """Mean residual (actual - proj) where the flag is on, minus where it is off.
    Continuous candidates: residual slope per standard deviation (simple regression)."""
    rs = [r for r in rows if r.get("played") and r.get("actual") is not None and r.get(proj) is not None]
    if cand in BINARY:
        on = [r for r in rs if r[cand]]
        off = [r for r in rs if not r[cand]]
        if len(on) < 30:
            return {"n_on": len(on)}
        a = cluster_mean([r["actual"] - r[proj] for r in on], [r["cluster"] for r in on])
        b = cluster_mean([r["actual"] - r[proj] for r in off], [r["cluster"] for r in off])
        se = math.sqrt((a["se"] or 0) ** 2 + (b["se"] or 0) ** 2) if a["se"] is not None else None
        d = a["mean"] - b["mean"]
        pct = d / statistics.mean(r[proj] for r in on) if on else None
        return {"n_on": len(on), "diff": round(d, 2), "se": None if se is None else round(se, 2),
                "z": None if not se else round(d / se, 1), "pct_of_proj": None if pct is None else round(pct, 3)}
    x = np.array([r[cand] for r in rs], float)
    y = np.array([r["actual"] - r[proj] for r in rs], float)
    if x.std() == 0:
        return {"n_on": 0}
    z = (x - x.mean()) / x.std()
    slope = float((z * (y - y.mean())).sum() / (z * z).sum())
    # Cluster-robust SE of the slope.
    e = (y - y.mean()) - slope * z
    sums = defaultdict(float)
    for zi, ei, r in zip(z, e, rs):
        sums[r["cluster"]] += zi * ei
    G = len(sums)
    se = math.sqrt(G / (G - 1) * sum(v * v for v in sums.values())) / float((z * z).sum())
    return {"n_on": len(rs), "slope_per_sd": round(slope, 3), "se": round(se, 3), "z": round(slope / se, 1)}


def dnp(rows, cand):
    """Healthy no-shows among projected starters (Sleeper 8+, no injury designation)."""
    rs = [r for r in rows if (r.get("sleeper") or 0) >= 8 and not r.get("status") and r.get("played") is not None]
    if cand not in BINARY:
        return None
    on = [r for r in rs if r[cand]]
    off = [r for r in rs if not r[cand]]
    if len(on) < 20:
        return {"n_on": len(on)}
    a = cluster_mean([0.0 if r["played"] else 1.0 for r in on], [r["cluster"] for r in on])
    b = cluster_mean([0.0 if r["played"] else 1.0 for r in off], [r["cluster"] for r in off])
    se = math.sqrt((a["se"] or 0) ** 2 + (b["se"] or 0) ** 2)
    return {"n_on": len(on), "rate_on": round(a["mean"], 3), "rate_off": round(b["mean"], 3),
            "z": round((a["mean"] - b["mean"]) / se, 1) if se else None}


# ---------------------------------------------------------------------------
def design(rows, names):
    return np.array([M._vector(r, names) for r in rows], float)


def ridge(X, y, w, lam=M.RIDGE):
    mu = (w[:, None] * X).sum(0) / w.sum()
    sd = np.sqrt((w[:, None] * (X - mu) ** 2).sum(0) / w.sum())
    sd[sd == 0] = 1.0
    Z = np.hstack([np.ones((len(X), 1)), (X - mu) / sd])
    P = np.eye(Z.shape[1]) * lam * w.sum() / len(X)
    P[0, 0] = 0.0
    A = Z.T @ (w[:, None] * Z) + P
    beta = np.linalg.solve(A, Z.T @ (w * y))
    return lambda Xn: np.hstack([np.ones((len(Xn), 1)), (Xn - mu) / sd]) @ beta


def weights(rows, current=None):
    count = defaultdict(int)
    for r in rows:
        count[r["season"]] += 1
    if current is None:   # leave-one-season-out: every training season equal
        return np.array([1.0 / count[r["season"]] for r in rows])
    return np.array([season_share(r["season"], current) / count[r["season"]] for r in rows])


def usable(r):
    return r.get("played") and r.get("actual") is not None


def keep_eval(r, pred):
    base = M.base_value(r)
    return max(pred, r.get("sleeper") or 0, base or 0) >= 3


def accuracy(rows, group, cand, base_names):
    """(LOSO 2020-2025 paired result, 2026 walk-forward paired result) for one candidate."""
    pos = GROUPS[group]

    rs = [r for r in rows if r["pos"] in pos and usable(r)]
    res = {}
    for label, splits in (("loso", [(lambda r, s=s: r["season"] != s and r["season"] < CONFIRM,
                                     lambda r, s=s: r["season"] == s, None) for s in range(2020, CONFIRM)]),
                          ("confirm", [(lambda r, w=w: r["season"] < CONFIRM or r["week"] < w,
                                        lambda r, w=w: r["season"] == CONFIRM and r["week"] == w, CONFIRM)
                                       for w in CONFIRM_WEEKS])):
        ea, eb, cl, pp = [], [], [], []
        for tr_f, te_f, cur in splits:
            tr = [r for r in rs if tr_f(r)]
            te = [r for r in rs if te_f(r)]
            if not te or len(tr) < 50:
                continue
            y = np.array([r["actual"] for r in tr]); w = weights(tr, cur)
            Xa, Ta = design(tr, base_names), design(te, base_names)
            fa = ridge(Xa, y, w)
            fb = ridge(np.hstack([Xa, np.array([[r[cand]] for r in tr])]), y, w)
            pa = np.maximum(fa(Ta), 0)
            pb = np.maximum(fb(np.hstack([Ta, np.array([[r[cand]] for r in te])])), 0)
            for r, a, b in zip(te, pa, pb):
                if not keep_eval(r, a):
                    continue
                ea.append(a - r["actual"]); eb.append(b - r["actual"]); cl.append(r["cluster"]); pp.append(r["pos"])
        d = paired_diff(ea, eb, cl)
        res[label] = {"n": d["n"], "mae": round(d["loss_a"], 4), "gain": round(d["mean"], 4),
                      "se": None if d["se"] is None else round(d["se"], 4),
                      "z": None if d["z"] is None else round(d["z"], 2),
                      "pct": round(d["mean"] / d["loss_a"], 4) if d["loss_a"] else None}
        if group == "skill":
            res[label]["by_pos"] = {}
            for p in pos:
                idx = [i for i, q in enumerate(pp) if q == p]
                dp = paired_diff([ea[i] for i in idx], [eb[i] for i in idx], [cl[i] for i in idx])
                res[label]["by_pos"][p] = {"gain": round(dp["mean"], 4), "z": None if dp["z"] is None else round(dp["z"], 2)}
    res["passes"] = all(res[k]["z"] is not None and res[k]["z"] > 2 and (res[k]["pct"] or 0) >= MIN_GAIN
                        for k in ("loso", "confirm"))
    res["passes_loso"] = res["loso"]["z"] is not None and res["loso"]["z"] > 2 and (res["loso"]["pct"] or 0) >= MIN_GAIN
    return res


def rest_weeks(rows) -> dict:
    """Weeks 17-18: players on teams whose seed is locked (clinched, 95%+ one
    seed) against everyone else. Every row with a Sleeper projection counts,
    a no-show as 0 points, so resting shows up whether he sat or played a half."""
    out = {}
    for w in (17, 18):
        for pos in ("QB", "RB", "WR", "TE", "ALL"):
            sub = [r for r in rows if r["season"] < CONFIRM and r["week"] == w and (r.get("sleeper") or 0) >= 3
                   and (pos == "ALL" and r["pos"] in ("QB", "RB", "WR", "TE") or r["pos"] == pos)]
            res = {}
            for flag in (1.0, 0.0):
                s = [r for r in sub if r["rest_risk"] == flag]
                if not s:
                    continue
                c = cluster_mean([(r.get("actual") or 0.0) - r["sleeper"] for r in s], [r["cluster"] for r in s])
                res["locked" if flag else "others"] = {
                    "n": len(s), "teams": len({(r["season"], r["team"]) for r in s}),
                    "resid": round(c["mean"], 2), "se": None if c["se"] is None else round(c["se"], 2),
                    "ratio": round(sum((r.get("actual") or 0.0) for r in s) / sum(r["sleeper"] for r in s), 3),
                    "played": round(sum(1 for r in s if r.get("played")) / len(s), 3)}
            if "locked" in res and "others" in res and res["locked"]["se"] is not None:
                d = res["locked"]["resid"] - res["others"]["resid"]
                se = math.sqrt(res["locked"]["se"] ** 2 + (res["others"]["se"] or 0) ** 2)
                res["diff"], res["z"] = round(d, 2), round(d / se, 1) if se else None
            out[f"W{w}|{pos}"] = res
    return out


def main():
    U = universe()
    rows = attach(load_rows(), U)
    print("rows", len(rows), flush=True)
    path = ROOT / "reports" / "team_state_effects.json"
    if sys.argv[1:] == ["rest"]:
        out = json.loads(path.read_text())
        out["rest"] = rest_weeks(rows)
        path.write_text(json.dumps(out, indent=1))
        print(json.dumps(out["rest"], indent=1))
        return
    out = {"n_rows": len(rows), "bias": {}, "dnp": {}, "accuracy": {}}
    hist = [r for r in rows if r["season"] < CONFIRM]
    conf = [r for r in rows if r["season"] == CONFIRM and r["week"] in CONFIRM_WEEKS]
    for group, pos in GROUPS.items():
        for p in (pos if group == "skill" else (pos[0],)):
            for c in CANDIDATES:
                sub_h = [r for r in hist if r["pos"] == p]
                sub_c = [r for r in conf if r["pos"] == p]
                for proj in ("sleeper",) + (("vol",) if p in ("RB", "WR", "TE") else ()):
                    out["bias"][f"{p}|{c}|{proj}"] = {"hist": bias(sub_h, c, proj), "2026": bias(sub_c, c, proj)}
                if p not in ("K", "DEF"):
                    out["dnp"][f"{p}|{c}"] = {"hist": dnp(sub_h, c), "2026": dnp(sub_c, c)}
        for c in CANDIDATES:
            for label, names in (("full", M.FACTORS[group]), ("simple", SIMPLE[group])):
                a = out["accuracy"][f"{group}|{c}|{label}"] = accuracy(rows, group, c, names)
                print(group, c, label, "loso", a["loso"]["gain"], a["loso"]["z"], "confirm", a["confirm"]["gain"],
                      a["confirm"]["z"], "PASS" if a["passes"] else "", flush=True)
    out["rest"] = rest_weeks(rows)
    path.write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
