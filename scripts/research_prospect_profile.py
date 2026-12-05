"""Retired 5 Dec 2026: expert ranks removed (owner; reports/remove_expert_ranks.md). The rank inputs this script
measured are no longer in own_model or keepers; kept as the record, it may measure nothing now.

Physical profile in the keeper prospect model (offline research; numpy). Owner, 4 Dec 2026, on
Caleb Douglas (Dolphins rookie WR): "Little hit in late rounds, but his profile (height etc.) could be
very useful in that offense." Pre-registered in reports/registry/prospect_profile_20261204.json.

    python scripts/research_prospect_profile.py [--combine .cache_profile/combine.csv]
        -> reports/registry/prospect_profile_20261204_results.json (+ tables on stdout)

Rows are the production rows (keepers_fit.prospect_rows with opportunity share, dynasty rank and the
off-season context, as `keepers_fit.py prospect` builds them): RB/WR/TE in their first or second
season s -> Weeks 1-14 points in s+1. Base = the production feature list per position
(keepers.prospect_feature_list), the same ridge, data-policy weights and fill as fit_prospect.
Held out by target season 2022-25 (each fitted on earlier targets only), 2026 partial (Weeks 1-11
scaled to 14) reported apart; graded on the error in expected points above replacement, paired per
player (prospect_breakout.paired's protocol).

Variants (pre-registered):
  V1_size   WR, TE      height, weight, BMI, no-combine flag
  V2_speed  WR, TE, RB  speed score (wt x 200 / forty^4), height, no-forty and no-combine flags
  V3_role   WR, TE      height, no-combine flag, red-zone opportunity share, aDOT, and height (centred)
                        x each: the owner's "useful in that offense"
  control   base vs base (must be exactly 0)
The combine is held before the draft: point-in-time for every row.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import pickle
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import keepers as K  # noqa: E402
import keepers_fit as KF  # noqa: E402
from sources import CACHE, ROOT  # noqa: E402

TARGETS = [2022, 2023, 2024, 2025]
LATE_PICK = 100
OUT = ROOT / "reports" / "registry" / "prospect_profile_20261204_results.json"
LOCAL = ROOT / ".cache_profile"
VARIANTS = {
    "control": {"pos": ("RB", "WR", "TE"), "feats": []},
    "V1_size": {"pos": ("WR", "TE"), "feats": ["ht", "wt", "bmi", "no_size"]},
    "V2_speed": {"pos": ("WR", "TE", "RB"), "feats": ["speed", "ht", "no_forty", "no_size"]},
    "V3_role": {"pos": ("WR", "TE"), "feats": ["ht", "no_size", "rz_sh", "adot", "ht_c_x_rz_sh", "ht_c_x_adot"]},
}
# Diagnostics, NOT pre-registered (added after the pre-registered results, to split V3): its role terms
# alone against the base, and V3's size terms on top of those role terms. Not eligible for adoption.
DIAGNOSTIC = {
    "D_role_only vs base": {"pos": ("WR", "TE"), "base": [], "feats": ["rz_sh", "adot"]},
    "V3 size terms vs D_role_only": {"pos": ("WR", "TE"), "base": ["rz_sh", "adot"],
                                     "feats": ["ht", "no_size", "ht_c_x_rz_sh", "ht_c_x_adot"]},
}
FILLED = {"ht", "wt", "bmi", "speed"}     # a missing value reads the weighted training mean (as fit_prospect)


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _norm(name: str) -> str:
    n = re.sub(r"[^a-z ]", "", (name or "").lower().replace(".", ""))
    return re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", "", n).replace(" ", "")


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def load_ids() -> dict:
    """Sleeper id -> {gsis, pfr, name}."""
    out = {}
    with (CACHE / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            sid = r.get("sleeper_id")
            if sid in (None, "", "NA"):
                continue
            g, p = r.get("gsis_id"), r.get("pfr_id")
            out[sid] = {"gsis": None if g in (None, "", "NA") else g, "pfr": None if p in (None, "", "NA") else p,
                        "name": r.get("name")}
    return out


def load_combine(path: Path) -> tuple[dict, dict, dict]:
    """({pfr_id: row}, {(norm name, season, pos): row}, {pos: mean height of 2000-2019 invitees})."""
    by_pfr, by_name, hts = {}, {}, defaultdict(list)
    with path.open(newline="") as fh:
        for r in csv.DictReader(fh):
            ht = r.get("ht") or ""
            h = None
            if "-" in ht:
                a, b = (_f(x) for x in ht.split("-")[:2])
                h = a * 12 + b if a is not None and b is not None else None
            row = {"ht": h, "wt": _f(r.get("wt")), "forty": _f(r.get("forty")), "season": int(r["season"]),
                   "pos": r.get("pos"), "name": r.get("player_name")}
            if r.get("pfr_id") not in (None, "", "NA"):
                by_pfr[r["pfr_id"]] = row
            by_name[(_norm(r.get("player_name")), int(r["season"]), r.get("pos"))] = row
            if h and int(r["season"]) < 2020:
                hts[r.get("pos")].append(h)
    return by_pfr, by_name, {p: sum(v) / len(v) for p, v in hts.items()}


def no_fetch(season: int, week: int) -> dict:
    """keepers_fit.week_stats without the network or a write (the shared cache is read-only)."""
    for f in (CACHE / f"sleeper_root_stats_nfl_{season}_{week}_season_type_regular.json",
              CACHE / f"sim_stats_{season}_{week}.json"):
        if f.exists():
            return {r["player_id"]: r.get("stats") or {} for r in json.loads(f.read_text()) if r.get("player_id")}
    raise FileNotFoundError(f"no cached Sleeper stats for {season} week {week}")


def base_inputs():
    from own_model import load_draft
    import own_model_eval as E
    KF.week_stats = no_fetch
    scoring = KF.SF.sim_scoring()
    players = KF.SF.sleeper_players()
    ids = load_ids()
    sl2g = {sid: v["gsis"] for sid, v in ids.items() if v["gsis"]}
    dg = load_draft(CACHE / "db_playerids.csv")
    draft = {sid: dg[g] for sid, g in sl2g.items() if g in dg}
    hist = E.history_from_cache()
    return scoring, players, ids, sl2g, draft, hist


def build_rows(cache: Path) -> tuple[list[dict], dict]:
    if cache.exists():
        return pickle.loads(cache.read_bytes())
    scoring, players, ids, sl2g, draft, hist = base_inputs()
    last = {s: (17 if s < 2021 else 18) for s in KF.SEASONS}
    last[2026] = 11
    tables = KF.young_tables(KF.SEASONS, scoring, players, last)
    tppg = KF.team_ppg(CACHE / "games.csv")
    rows = KF.prospect_rows(tables, players, draft, tppg, lambda pid, s: K.opportunity_share(hist, sl2g.get(pid), s),
                            KF.prospect_extra_inputs(hist, sl2g))
    for r in rows:
        r["pick"] = draft.get(r["pid"], (None, None))[1]
        r["draft_year"] = draft.get(r["pid"], (None, None))[0]
        r["gsis"] = sl2g.get(r["pid"])
        r["name"] = (ids.get(r["pid"]) or {}).get("name") or (players.get(r["pid"]) or {}).get("full_name")
        if r["target"] == 2026:   # partial: Weeks 1-11 of 14
            r["y"] = r["y"] * 14 / 11
    add_role(rows, hist)
    out = (rows, {"tppg": tppg})
    cache.write_bytes(pickle.dumps(out))
    return out


def add_role(rows: list[dict], hist) -> None:
    """rz_sh: his red-zone opportunities over his team's red-zone plays in the team games he played in s
    (nflverse play-by-play, features.pbp_aggregates); adot: receiving air yards per target in s, shrunk
    20 targets toward his position's league aDOT that season."""
    pbp, ay = {}, {}
    for s in sorted({r["season"] for r in rows}):
        pbp[s] = json.loads((CACHE / f"pbp_agg_{s}.json").read_text())
        lg = defaultdict(lambda: [0.0, 0.0])
        with (CACHE / f"stats_player_week_{s}.csv").open(newline="") as fh:
            for r in csv.DictReader(fh):
                if r.get("season_type") != "REG" or r.get("position") not in K.PROSPECT_POS:
                    continue
                a, t = _f(r.get("receiving_air_yards")) or 0.0, _f(r.get("targets")) or 0.0
                v = ay.setdefault((r["player_id"], s), [0.0, 0.0])
                v[0] += a
                v[1] += t
                lg[r["position"]][0] += a
                lg[r["position"]][1] += t
        ay[("_lg", s)] = {p: (v[0] / v[1] if v[1] else 0.0) for p, v in lg.items()}
    for r in rows:
        s, g = r["season"], r.get("gsis")
        gm = [(k, x) for k, x in (hist.games.get(g or "") or []) if k[0] == s]
        rz = pbp[s]["rz"]
        trz = pbp[s]["team_rz"]
        me = sum(rz.get(f"{g}|{k[1]}", 0) for k, _ in gm)
        tm = sum(trz.get(f"{x['team']}|{k[1]}", 0) for k, x in gm)
        r["rz_sh"] = me / tm if tm else 0.0
        prior = ay[("_lg", s)].get(r["pos"], 8.0)
        a, t = ay.get((g, s), [0.0, 0.0])
        r["adot"] = (a + 20 * prior) / (t + 20)


def add_profile(rows: list[dict], ids: dict, comb: tuple) -> None:
    by_pfr, by_name, ht_mu = comb
    for r in rows:
        c = None
        pfr = (ids.get(r["pid"]) or {}).get("pfr")
        if pfr:
            c = by_pfr.get(pfr)
        if c is None and r.get("draft_year"):
            for yr in (r["draft_year"], r["draft_year"] - 1):
                c = by_name.get((_norm(r.get("name")), yr, r["pos"]))
                if c:
                    break
        c = c or {}
        ht, wt, fo = c.get("ht"), c.get("wt"), c.get("forty")
        r["combine"] = bool(c)
        r["ht"], r["wt"] = ht, wt
        r["bmi"] = 703 * wt / ht ** 2 if (ht and wt) else None
        r["speed"] = wt * 200 / fo ** 4 if (wt and fo) else None
        r["no_size"] = 0.0 if (ht and wt) else 1.0
        r["no_forty"] = 0.0 if fo else 1.0
        hc = (ht - ht_mu.get(r["pos"], 72.0)) if ht else 0.0      # missing: the position mean (0)
        r["ht_c"] = hc
        r["ht_c_x_rz_sh"] = hc * r["rz_sh"]
        r["ht_c_x_adot"] = hc * r["adot"]


# ---------------------------------------------------------------------------
# Fit and grade (keepers_fit.fit_prospect, with the fill extended to the profile inputs)
# ---------------------------------------------------------------------------
def fit(rows: list[dict], t: int, pos: str, feats: list[str]):
    rs = [r for r in rows if r["pos"] == pos and r["target"] < t]
    if len(rs) < 40:
        return None
    latest = max(r["target"] for r in rs)
    cnt = defaultdict(int)
    for r in rs:
        cnt[r["target"]] += 1
    w = np.array([K.season_share(r["target"], latest + 1) / cnt[r["target"]] for r in rs])
    fill = {}
    for k in feats:
        if k in K.PROSPECT_EXTRA.get(pos, []) or k in FILLED:
            kn = [(wi, r[k]) for wi, r in zip(w, rs) if r.get(k) is not None]
            fill[k] = round(float(sum(a * b for a, b in kn) / sum(a for a, _ in kn)), 4) if kn else 0.0
    X = np.array([[1.0] + [r[k] if r.get(k) is not None else fill.get(k, 0.0) for k in feats] for r in rs])
    y = np.array([r["y"] for r in rs])
    sd_x = X[:, 1:].std(axis=0) + 1e-9
    lam = np.diag([0.0] + list(sd_x ** 2)) * w.sum() * 0.5
    beta = np.linalg.solve(X.T @ (X * w[:, None]) + lam, X.T @ (w * y))
    res = y - X @ beta
    return {"beta": beta, "feats": feats, "fill": fill, "sd": float(np.sqrt(np.sum(w * res ** 2) / w.sum())),
            "n": len(rs)}


def predict(m, r) -> tuple[float, float]:
    x = [r[k] if r.get(k) is not None else m["fill"].get(k, 0.0) for k in m["feats"]]
    return max(float(m["beta"][0] + np.dot(m["beta"][1:], x)), 0.0), m["sd"]


def _st(d) -> dict:
    d = np.array(d, dtype=float)
    if len(d) == 0:
        return {"n": 0}
    se = float(d.std(ddof=1) / math.sqrt(len(d))) if len(d) > 1 else 0.0
    return {"n": len(d), "gain": round(float(d.mean()), 4), "se": round(se, 4),
            "z": round(float(d.mean()) / se, 2) if se > 0 else (0.0 if not d.any() else None),
            "better": round(float((d > 1e-9).mean()), 3), "worse": round(float((d < -1e-9).mean()), 3)}


def paired(rows, pos, base, cand) -> dict:
    repl = (K.load_params().get("replacement") or {}).get(pos, 0.0)
    d = {"all": [], "late": [], "mid_rookie": [], "2026": []}
    by_t, err_b = defaultdict(list), []
    late_err = []
    for t in TARGETS + [2026]:
        mb, mc = fit(rows, t, pos, base), fit(rows, t, pos, cand)
        if mb is None:
            continue
        for r in rows:
            if r["target"] != t or r["pos"] != pos:
                continue
            y = max(r["y"] - repl, 0.0)
            pb, sb = predict(mb, r)
            pc, sc = predict(mc, r)
            eb, ec = abs(K.expected_par(pb - repl, sb) - y), abs(K.expected_par(pc - repl, sc) - y)
            if t == 2026:
                d["2026"].append(eb - ec)
                continue
            d["all"].append(eb - ec)
            err_b.append(eb)
            by_t[t].append(eb - ec)
            if r["pick"] is None or r["pick"] > LATE_PICK:
                d["late"].append(eb - ec)
                late_err.append(eb)
            if r["rookie"] and r["pick"] and 50 <= r["pick"] <= 150:
                d["mid_rookie"].append(eb - ec)
    out = {k: _st(v) for k, v in d.items()}
    mu = float(np.mean(err_b))
    out["all"]["pct"] = round(out["all"]["gain"] / mu, 4) if mu else 0.0
    out["all"]["err_base"] = round(mu, 3)
    if late_err:
        out["late"]["pct"] = round(out["late"]["gain"] / float(np.mean(late_err)), 4)
    out["by_target"] = {t: _st(v) for t, v in sorted(by_t.items())}
    return out


def verdict(c: dict) -> dict:
    a = c["all"]
    wins = sum(1 for v in c["by_target"].values() if v.get("z") is not None and v["z"] >= -1)
    z, pct, z26, zl = a.get("z"), a.get("pct") or 0.0, c["2026"].get("z"), c["late"].get("z")
    two = z is not None and z > 2 and pct >= 0.005 and wins >= 3 and (z26 is None or z26 >= -1)
    snd = all(x is not None and x >= -1 for x in (z, z26, zl))   # as prospect_eval.verdict
    return {"two_se": two, "sound": snd, "wins_or_ties": wins, "path": "2-SE" if two else ("sound" if snd else None)}


# ---------------------------------------------------------------------------
# Reference check and live check
# ---------------------------------------------------------------------------
def wilson(k: int, n: int) -> tuple[float, float]:
    if not n:
        return (0.0, 0.0)
    p, z = k / n, 1.96
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return round(c - h, 3), round(c + h, 3)


def height_terciles(rows: list[dict], lo: int = 50, hi: int = 150, undrafted: bool = False) -> dict:
    """Rookie WRs picked lo-hi (and undrafted when asked), rookie seasons 2020-24: the share whose next
    season (Weeks 1-14) beats a 10th-round pick's value in points above replacement, by height tercile."""
    repl = (K.load_params().get("replacement") or {}).get("WR", 0.0)
    bar = K.round_value(10, 12)
    g = [r for r in rows if r["pos"] == "WR" and r["rookie"] and r["target"] <= 2025
         and ((r["pick"] and lo <= r["pick"] <= hi) or (undrafted and not r["pick"]))]
    known = sorted([r for r in g if r.get("ht")], key=lambda r: r["ht"])
    n = len(known)
    cuts = (known[n // 3]["ht"], known[2 * n // 3]["ht"]) if n >= 3 else (0, 0)
    out = {"bar_points_above_replacement": round(bar, 1), "rows": len(g), "with_height": n,
           "cuts_in": cuts, "terciles": {}}
    groups = {"short": [r for r in known if r["ht"] < cuts[0]],
              "middle": [r for r in known if cuts[0] <= r["ht"] < cuts[1]],
              "tall": [r for r in known if r["ht"] >= cuts[1]],
              "no combine height": [r for r in g if not r.get("ht")]}
    for k, rs in groups.items():
        hit = sum(1 for r in rs if max(r["y"] - repl, 0.0) > bar)
        out["terciles"][k] = {"n": len(rs), "hits": hit, "rate": round(hit / len(rs), 3) if rs else None,
                              "ci95": wilson(hit, len(rs)),
                              "ht_range": [min((r["ht"] for r in rs if r.get("ht")), default=None),
                                           max((r["ht"] for r in rs if r.get("ht")), default=None)],
                              "hits_named": [f"{r['name']} ({r['season']}, pick {r['pick']}, {r['y']:.0f})"
                                             for r in rs if max(r["y"] - repl, 0.0) > bar]}
    return out


def live_rows(ids: dict, comb: tuple, week: int) -> list[dict]:
    """Season 2026 rows as the live build sees them (Weeks 1..week, today's dynasty ranks, the
    off-season inputs unknown -> fill)."""
    scoring, players, ids2, sl2g, draft, hist = base_inputs()
    t26 = KF.young_tables([2026], scoring, players, {2026: week})[2026]
    tppg = KF.team_ppg(CACHE / "games.csv")
    dyn = K.load_dynasty() if hasattr(K, "load_dynasty") else None   # retired 5 Dec 2026
    ext = KF.prospect_extra_inputs(hist, sl2g)

    def extra(pid, s, pos):
        o = ext(pid, s, pos)
        if pos in getattr(K, "DYN_CAP", {}):   # retired 5 Dec 2026: no dynasty rank
            o.update(K.dynasty_features((dyn["ranks"].get(pos) or {}).get(pid), pos) if dyn
                     else K.dynasty_features(None, pos, False))
        return o
    rows = KF.prospect_rows({2026: t26, 2027: {}}, players, draft, tppg,
                            lambda pid, s: K.opportunity_share(hist, sl2g.get(pid), s), extra)
    for r in rows:
        r["pick"] = draft.get(r["pid"], (None, None))[1]
        r["draft_year"] = draft.get(r["pid"], (None, None))[0]
        r["gsis"] = sl2g.get(r["pid"])
        r["name"] = (ids.get(r["pid"]) or {}).get("name") or (players.get(r["pid"]) or {}).get("full_name")
    add_role(rows, hist)
    add_profile(rows, ids, comb)
    return rows


def live_check(rows, lrows, name: str, variants: dict) -> dict:
    out = {}
    lr = [r for r in lrows if (r.get("name") or "") == name]
    if not lr:
        return {"error": f"{name} not in the live rows"}
    r = lr[0]
    repl = (K.load_params().get("replacement") or {}).get(r["pos"], 0.0)
    bar = K.round_value(10, 12)
    base = K.prospect_feature_list(r["pos"])
    out["inputs"] = {k: (round(r[k], 3) if isinstance(r.get(k), float) else r.get(k))
                     for k in base + ["ht", "wt", "bmi", "speed", "rz_sh", "adot", "pick", "games"]}
    for vn, feats in [("base", base)] + [(k, base + v["feats"]) for k, v in variants.items() if k != "control"]:
        m = fit(rows, 2026, r["pos"], feats)   # as production: keepers_fit fits on targets before 2026
        p, sd = predict(m, r)
        out[vn] = {"proj": round(p, 1), "sd": round(sd, 1), "p_worth_10th": round(K.p_worth(p - repl - bar, sd), 3),
                   "coef": {k: round(float(b), 3) for k, b in zip(["intercept"] + feats, m["beta"])
                            if k in ("ht", "wt", "bmi", "speed", "no_size", "no_forty", "rz_sh", "adot",
                                     "ht_c_x_rz_sh", "ht_c_x_adot")}}
    return out


def coverage(rows: list[dict]) -> dict:
    out = {}
    for pos in K.PROSPECT_POS:
        for s in sorted({r["season"] for r in rows}):
            rs = [r for r in rows if r["pos"] == pos and r["season"] == s]
            out[f"{pos} {s}"] = {"rows": len(rs), "size": sum(1 for r in rs if r.get("ht") and r.get("wt")),
                                 "forty": sum(1 for r in rs if not r["no_forty"]),
                                 "late_rows": sum(1 for r in rs if r["pick"] is None or r["pick"] > LATE_PICK),
                                 "late_size": sum(1 for r in rs if (r["pick"] is None or r["pick"] > LATE_PICK)
                                                  and r.get("ht") and r.get("wt"))}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--combine", default=str(LOCAL / "combine.csv"))
    ap.add_argument("--rows", default=str(LOCAL / "rows.pkl"))
    ap.add_argument("--live-week", type=int, default=12)
    ap.add_argument("--player", default="Caleb Douglas")
    a = ap.parse_args()
    LOCAL.mkdir(exist_ok=True)
    rows, _meta = build_rows(Path(a.rows))
    ids = load_ids()
    comb = load_combine(Path(a.combine))
    add_profile(rows, ids, comb)
    cov = coverage(rows)
    res, ver = {}, {}
    for vn, v in VARIANTS.items():
        for pos in v["pos"]:
            base = K.prospect_feature_list(pos)
            c = paired(rows, pos, base, base + v["feats"])
            res.setdefault(vn, {})[pos] = c
            ver.setdefault(vn, {})[pos] = verdict(c)
    diag = {}
    for dn, v in DIAGNOSTIC.items():
        for pos in v["pos"]:
            base = K.prospect_feature_list(pos) + v["base"]
            diag.setdefault(dn, {})[pos] = paired(rows, pos, base, base + v["feats"])
    res_print = dict(res, **{f"[diag] {k}": v for k, v in diag.items()})
    ver_print = dict(ver, **{f"[diag] {k}": {pos: verdict(c) for pos, c in v.items()} for k, v in diag.items()})
    print(f"{len(rows)} rows")
    print("variant  | pos | base err | gain % (z) | by season z (2022-25) | late % (z) | picks 50-150 rookies z | 2026 z | path")
    for vn, pr in res_print.items():
        for pos, c in pr.items():
            a_ = c["all"]
            print(f"{vn:9s}| {pos} | {a_['err_base']} | {100 * a_['pct']:+.2f}% ({a_['z']}) | "
                  + " ".join(f"{t}:{x.get('z')}" for t, x in c["by_target"].items())
                  + f" | {100 * (c['late'].get('pct') or 0):+.1f}% ({c['late'].get('z')}) | {c['mid_rookie'].get('z')} "
                  f"| {c['2026'].get('z')} | {ver_print[vn][pos]['path'] or 'no'}")
    ht = {"picks 50-150": height_terciles(rows),
          "all rookie WRs (any pick, undrafted too)": height_terciles(rows, 1, 400, True)}
    print(json.dumps(ht, indent=1))
    lrows = live_rows(ids, comb, a.live_week)
    live = live_check(rows, lrows, a.player, VARIANTS)
    print(json.dumps(live, indent=1))
    OUT.write_text(json.dumps({"rows": len(rows), "coverage": cov, "results": res, "verdicts": ver, "diagnostics_not_preregistered": diag,
                               "height_terciles": ht, "live": {a.player: live}}, indent=1, default=float))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
