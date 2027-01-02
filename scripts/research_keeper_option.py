"""Keeper value as an option: is the keeper SD calibrated, and what does E[max(0, V)] add?
(offline research, numpy allowed; reports/research_keeper_option.md)

    python scripts/research_keeper_option.py [--rows ROWS.json]

Rolling origin, the keeper models' own held-out seasons: for each target season t in 2022-2025
the carryover (and, for young WR/TE, the prospect model) is fitted on target seasons before t
(keepers_fit.fit_carryover / fit_prospect) and predicts Weeks 1-14 points in t for every
player row of season t-1. Each row is then priced at every keepable round (2-13) as
keepers.player_value prices a keeper:

    value  = expected_par(proj - repl, sd_proj) - pick_value(round)
    sd     = sqrt(sd_proj^2 + band_sd(round)^2)
    realised surplus S = max(points_t - repl_t, 0) - pick_value(round)   (the pick curve's unit)

and compared on: the SD (coverage of +-1 SD, realised RMSE / mean SD, by tier and model), the
calibration slope of S on value, and how well three keeper worths predict max(0, S):
    floor  max(0, value)                       (today's keeper_loss)
    normal E[max(0, N(value, sd))]             (the option on the published (value, sd))
    exact  E[max(0, X - repl - pick)]          (the option on the projection itself, X ~ N(proj, sd_proj))
and the chance of being worth keeping, P(S > 0), binned against what happened.
Replacement for the prediction is the mean of the three seasons before t (point in time); the
realised side uses season t's own replacement, as the pick curve does. The pick curve is the live
one (fitted on this league's 2023-25 drafts), the same constant on both sides.
"""
from __future__ import annotations

import argparse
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

TARGETS = [2022, 2023, 2024, 2025]
ROUNDS = list(range(2, 14))
TIER = {"early (2-4)": range(2, 5), "mid (5-8)": range(5, 9), "late (9-13)": range(9, 14)}


def phi(z):
    return math.exp(-z * z / 2) / math.sqrt(2 * math.pi)


def cdf(z):
    return 0.5 * math.erfc(-z / math.sqrt(2))


def build_rows(targets=None, seasons=None) -> list[dict]:
    """Held-out (prediction, outcome) rows, one per player and target season. targets and seasons
    default to this study's (2022-2025 from seasons 2020-2025); research_keeper_adp.py passes 2022-2026."""
    import sim_fit as SF
    scoring, players = SF.sim_scoring(), SF.sleeper_players()
    targets = list(TARGETS if targets is None else targets)
    seasons = list(range(2020, 2026) if seasons is None else seasons)
    last = {s: (17 if s < 2021 else 18) for s in seasons}
    full = {s: KF.season_table(s, last[s], scoring, players) for s in seasons}
    repl = {s: KF.replacement(full[s]) for s in seasons}
    crows = KF.pairs(full, players)
    # prospect rows (as keepers_fit.prospect_main builds them)
    from own_model import load_draft
    import own_model_eval as E
    ids = {}
    with (KF.CACHE / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("sleeper_id") not in (None, "", "NA"):
                ids[r["sleeper_id"]] = r.get("gsis_id")
    dg = load_draft(KF.CACHE / "db_playerids.csv")
    draft = {sid: dg[g] for sid, g in ids.items() if g in dg}
    young = KF.young_tables(seasons, scoring, players, last)
    hist = E.history_from_cache()
    prows = KF.prospect_rows(young, players, draft, KF.team_ppg(KF.CACHE / "games.csv"),
                             lambda pid, s: K.opportunity_share(hist, ids.get(pid), s),
                             KF.prospect_extra_inputs(hist, ids))
    live = K.load_params()
    adopted = [p for p in (live.get("prospect") or {}) if p in K.PROSPECT_POS]
    out = []
    for t in targets:
        cm = KF.fit_carryover(crows, t)
        pm = KF.fit_prospect(prows, t)
        rp = {pos: float(np.mean([repl[s][pos] for s in (t - 3, t - 2, t - 1) if s in repl])) for pos in K.POSITIONS}
        seen = set()
        for r in prows:
            if r["target"] != t or r["pos"] not in adopted or r["pos"] not in pm:
                continue
            p, psd = K.prospect_project(r["pos"], r, {"prospect": pm})
            seen.add(r["pid"])
            out.append({"pid": r["pid"], "pos": r["pos"], "target": t, "model": "prospect", "proj": p, "sd": psd,
                        "repl": rp[r["pos"]], "y": r["y"], "repl_t": repl[t][r["pos"]]})
        for r in crows:
            if r["target"] != t or r["pos"] in K.NO_KEEP or r["pos"] not in cm or r["pid"] in seen:
                continue
            p, csd = K.project(r["pos"], r["ppg"], r["games"], r["age"], {"carryover": cm})
            out.append({"pid": r["pid"], "pos": r["pos"], "target": t, "model": "carryover", "proj": p, "sd": csd,
                        "repl": rp[r["pos"]], "y": r["y"], "repl_t": repl[t][r["pos"]]})
    return out


def priced(rows: list[dict], params: dict, teams: int = 12) -> list[dict]:
    """Every row at every keepable round."""
    out = []
    for r in rows:
        par = K.expected_par(r["proj"] - r["repl"], r["sd"])
        realised_par = max(r["y"] - r["repl_t"], 0.0)
        for rnd in ROUNDS:
            pick = (rnd - 1) * teams + (teams + 1) / 2
            pv, lo, hi = K.pick_value(pick, params)
            sd = math.sqrt(r["sd"] ** 2 + ((hi - lo) / 3.92) ** 2)
            value = par - pv
            out.append({**r, "round": rnd, "pv": pv, "value": value, "vsd": sd, "S": realised_par - pv,
                        "par": par})
    return out


def tier_of(rnd):
    return next(k for k, v in TIER.items() if rnd in v)


def level_of(x: dict, params: dict, teams: int = 12) -> str:
    """The tier of the round a player's projected par is worth (the round he'd be drafted in):
    early when his par beats the middle of round 4, mid down to round 8, late below."""
    if x["par"] >= K.round_value(4, teams, params):
        return "early (2-4)"
    return "mid (5-8)" if x["par"] >= K.round_value(8, teams, params) else "late (9-13)"


def level_calib(rows: list[dict], params: dict) -> dict:
    """Raw-points SD check (the SD the option reads) by projected level and model."""
    out = {}
    for x in rows:
        x["par"] = K.expected_par(x["proj"] - x["repl"], x["sd"])
    g = defaultdict(list)
    for x in rows:
        g[level_of(x, params)].append(x)
        g[level_of(x, params) + " / " + x["model"]].append(x)
        g[x["model"]].append(x)
    for k, xs in sorted(g.items()):
        z = np.array([(x["y"] - x["proj"]) / x["sd"] for x in xs])
        out[k] = {"n": len(xs), "rmse_over_sd": float(np.sqrt(np.mean(z ** 2))), "cover1": float(np.mean(np.abs(z) <= 1)),
                  "bias_sd": float(z.mean()), "above_1.5": float(np.mean(z > 1.5)), "above_2": float(np.mean(z > 2)),
                  "slope": float(np.polyfit([x["proj"] for x in xs], [x["y"] for x in xs], 1)[0])}
    return out


def calib(px: list[dict], scale: dict | None = None) -> dict:
    """SD check by tier and model: coverage of +-1 SD for the value and for raw points,
    realised RMSE / mean SD, the slope of S on value."""
    groups = defaultdict(list)
    for x in px:
        for g in (("all",), (tier_of(x["round"]),), (x["model"],), (tier_of(x["round"]), x["model"])):
            groups[" / ".join(g)].append(x)
    out = {}
    for g, xs in groups.items():
        v = np.array([x["value"] for x in xs])
        s = np.array([x["S"] for x in xs])
        sd = np.array([x["vsd"] for x in xs])
        raw = np.array([(x["y"] - x["proj"]) / x["sd"] for x in xs])
        slope = float(np.polyfit(v, s, 1)[0]) if len(set(v.round(3))) > 2 else float("nan")
        out[g] = {"n_rows": len(xs), "n_players": len({(x["pid"], x["target"]) for x in xs}),
                  "cover_value": float(np.mean(np.abs(s - v) <= sd)),
                  "cover_raw": float(np.mean(np.abs(raw) <= 1)),
                  "rmse_over_sd": float(np.sqrt(np.mean((s - v) ** 2)) / np.mean(sd)),
                  "raw_rmse_over_sd": float(np.sqrt(np.mean(raw ** 2))),
                  "bias": float(np.mean(s - v)), "slope": slope}
    return out


def worths(x: dict, k_sd: float = 1.0) -> dict:
    v, sd = x["value"], x["vsd"] * k_sd
    z = v / sd
    m = x["proj"] - x["repl"] - x["pv"]
    zs = m / (x["sd"] * k_sd)
    return {"floor": max(v, 0.0), "normal": v * cdf(z) + sd * phi(z), "exact": K.expected_par(m, x["sd"] * k_sd),
            "p_normal": cdf(z), "p_exact": cdf(zs)}


def compare(px: list[dict], k_sd: float = 1.0) -> dict:
    """Error of each worth against realised max(0, S), by tier, with paired SEs (player clusters)."""
    out = {}
    for name, xs in [("all", px)] + [(t, [x for x in px if tier_of(x["round"]) == t]) for t in TIER] + \
            [(m, [x for x in px if x["model"] == m]) for m in ("carryover", "prospect")]:
        if not xs:
            continue
        err = {k: [] for k in ("floor", "normal", "exact")}
        cl = defaultdict(lambda: defaultdict(float))
        for x in xs:
            w, tgt = worths(x, k_sd), max(x["S"], 0.0)
            for k in err:
                e = abs(w[k] - tgt)
                err[k].append(e)
                cl[(x["pid"], x["target"])][k] += e
        res = {k: float(np.mean(e)) for k, e in err.items()}
        tg = np.array([max(x["S"], 0.0) for x in xs])
        ws = {k: np.array([worths(x, k_sd)[k] for x in xs]) for k in err}
        res["realised_mean"] = float(tg.mean())
        for k, w in ws.items():
            res[f"rmse_{k}"] = float(np.sqrt(np.mean((w - tg) ** 2)))
            res[f"mean_{k}"] = float(w.mean())
        n = len(xs)
        for k in ("normal", "exact"):
            d = np.array([c["floor"] - c[k] for c in cl.values()])   # >0: k better than floor
            res[f"gain_{k}"] = float(d.sum() / n)
            res[f"z_{k}"] = float(d.mean() / (d.std(ddof=1) / math.sqrt(len(d)))) if d.std() > 0 else 0.0
        res["n"] = n
        out[name] = res
    return out


def p_bins(px: list[dict], key: str, k_sd: float = 1.0) -> list[dict]:
    edges = [0, .05, .10, .15, .20, .25, .30, .40, .50, .60, .80, 1.01]
    b = defaultdict(lambda: [0, 0.0, 0.0])
    for x in px:
        p = worths(x, k_sd)[key]
        i = next(j for j in range(len(edges) - 1) if edges[j] <= p < edges[j + 1])
        b[i][0] += 1
        b[i][1] += p
        b[i][2] += 1.0 if x["S"] > 0 else 0.0
    return [{"bin": f"{edges[i]:.2f}-{min(edges[i + 1], 1):.2f}", "n": v[0], "mean_p": v[1] / v[0],
             "worth": v[2] / v[0]} for i, v in sorted(b.items())]


def threshold(px: list[dict], key: str, k_sd: float = 1.0) -> list[dict]:
    """For each cut: share flagged, realised worth rate above and below it."""
    out = []
    for c in (.10, .15, .20, .25, .30, .35, .40):
        up = [x for x in px if worths(x, k_sd)[key] >= c]
        dn = [x for x in px if worths(x, k_sd)[key] < c]
        out.append({"cut": c, "flagged": len(up) / len(px),
                    "worth_above": np.mean([x["S"] > 0 for x in up]) if up else float("nan"),
                    "worth_below": np.mean([x["S"] > 0 for x in dn]) if dn else float("nan"),
                    "caught": sum(x["S"] > 0 for x in up) / max(sum(x["S"] > 0 for x in px), 1)})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=Path, default=None, help="cache of held-out rows (json)")
    a = ap.parse_args()
    if a.rows and a.rows.exists():
        rows = json.loads(a.rows.read_text())
    else:
        rows = build_rows()
        if a.rows:
            a.rows.write_text(json.dumps(rows))
    params = K.load_params()
    px = priced(rows, params)
    res = {"rows": len(rows), "by_model": {m: sum(r["model"] == m for r in rows) for m in ("carryover", "prospect")},
           "calib": calib(px), "compare": compare(px),
           "p_bins_normal": p_bins(px, "p_normal"), "p_bins_exact": p_bins(px, "p_exact"),
           "thr_normal": threshold(px, "p_normal"), "thr_exact": threshold(px, "p_exact")}
    # rescaled SD: realised RMSE / SD of raw points (the input the option reads), by model
    res["raw_scale"] = {m: res["calib"][m]["raw_rmse_over_sd"] for m in ("carryover", "prospect") if m in res["calib"]}
    # candidates only: rows with a real chance (p_exact >= 2%), where a keeper decision is live
    live = [x for x in px if worths(x)["p_exact"] >= 0.02]
    res["compare_live"] = compare(live)
    res["level_calib"] = level_calib(rows, params)
    res["p_bins_exact_prospect"] = p_bins([x for x in px if x["model"] == "prospect"], "p_exact")
    res["p_bins_exact_late"] = p_bins([x for x in px if x["round"] >= 9], "p_exact")
    res["base_rate"] = float(np.mean([x["S"] > 0 for x in px]))
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
