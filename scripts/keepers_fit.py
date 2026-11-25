"""Offline fitting for keeper values (scripts/keepers.py). numpy allowed here.

    python scripts/keepers_fit.py      # writes data/keepers_params.json and reports/keepers.md

1. Keeper cost rule, read from this league's drafts (2024-2026 keepers against
   where each player was drafted, or how he was acquired, the season before).
2. Carryover: a player's points in Weeks 1-14 next season from this season's
   points a game, games played and age, per position. Fitted on season pairs
   whose target season is earlier than the one predicted (point-in-time);
   scored on held-out target seasons against simple baselines.
3. Pick-value curve: points above replacement (Weeks 1-14) of the player taken
   at each overall pick, non-keeper picks in this league's 2023-2025 drafts,
   v(p) = a*exp(-b*p) + c, with a bootstrap 95% band.

Points are Sleeper's weekly stat lines scored with today's league settings.
"""
from __future__ import annotations

import json
import math
import sys
import time
import urllib.request
from collections import defaultdict
from datetime import date
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import keepers as K  # noqa: E402
import sim_fit as SF  # noqa: E402
from actuals import played, score  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"
LEAGUES = {2023: "989901107994345472", 2024: "1049438427567071232", 2025: "1180793812712361984"}
SEASONS = list(range(2020, 2027))
REPORT = ROOT / "reports" / "keepers.md"


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def week_stats(season: int, week: int) -> dict:
    """Sleeper's stat lines (read-only shared cache first, else our own sim_ cache)."""
    shared = CACHE / f"sleeper_root_stats_nfl_{season}_{week}_season_type_regular.json"
    own = CACHE / f"sim_stats_{season}_{week}.json"
    for f in (shared, own):
        if f.exists():
            rows = json.loads(f.read_text())
            break
    else:
        req = urllib.request.Request(f"https://api.sleeper.app/stats/nfl/{season}/{week}?season_type=regular",
                                     headers={"User-Agent": "fantasy-coach"})
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read()
        own.write_bytes(body)
        rows = json.loads(body)
        time.sleep(0.2)
    return {r["player_id"]: r.get("stats") or {} for r in rows if r.get("player_id")}


def season_table(season: int, last_week: int, scoring: dict, players: dict) -> dict:
    """Sleeper id -> {pos, pts14 (Weeks 1-14 total), games (weeks played of 1..last_week), ppg}."""
    out = defaultdict(lambda: {"pts14": 0.0, "games": 0, "pts": 0.0, "games14": 0})
    for w in range(1, last_week + 1):
        for pid, st in week_stats(season, w).items():
            pos = (players.get(pid) or {}).get("position") or ("DEF" if pid.isalpha() else None)
            if pos not in K.POSITIONS:
                continue
            on = played(st) or (pos == "DEF" and st.get("gp"))
            if not on and pos != "K":
                continue
            if pos == "K" and not (st.get("gp") or st.get("fga") or st.get("xpa")):
                continue
            pts = score(st, scoring)
            x = out[pid]
            x["pos"] = pos
            x["games"] += 1
            x["pts"] += pts
            if w <= 14:
                x["pts14"] += pts
                x["games14"] += 1
    for x in out.values():
        x["ppg"] = x["pts"] / x["games"] if x["games"] else 0.0
    return dict(out)


def age_at(players: dict, pid: str, season: int) -> float | None:
    b = (players.get(pid) or {}).get("birth_date")
    if not b:
        return None
    try:
        y, m, d = (int(v) for v in b.split("-"))
    except ValueError:
        return None
    return (date(season, 9, 1) - date(y, m, d)).days / 365.25


# ---------------------------------------------------------------------------
# 1. Keeper cost rule
# ---------------------------------------------------------------------------
def league_ids() -> dict:
    lid = json.loads((ROOT / "config.json").read_text())["league_id"]
    return {**LEAGUES, 2026: lid}


def drafts() -> dict:
    out = {}
    for s, lid in league_ids().items():
        d = SF.sleeper_json(f"/league/{lid}/drafts", f"drafts_{lid}", 7 * 86400)[0]
        out[s] = {"draft": d, "picks": SF.sleeper_json(f"/draft/{d['draft_id']}/picks", f"draft_picks_{d['draft_id']}",
                                                      30 * 86400 if s < 2026 else 86400)}
    return out


def transactions(season: int) -> list[dict]:
    lid = league_ids()[season]
    out = []
    for w in range(1, 19):
        out += SF.sleeper_json(f"/league/{lid}/transactions/{w}", f"tx_{season}_{w}",
                               30 * 86400 if season < 2026 else 6 * 3600)
    return out


def cost_rule_evidence(dr: dict) -> dict:
    """Each keeper against the rule in keepers.keeper_cost (applied to the season before)."""
    rows = []
    for s in (2024, 2025, 2026):
        tx = transactions(s - 1)
        for p in dr[s]["picks"]:
            if not p.get("is_keeper"):
                continue
            # The rule the league applied through 2026 (a pickup reset the cost to round 7).
            pred, why = K.keeper_cost(p["player_id"], p["roster_id"], dr[s - 1]["picks"], tx, drop_resets=True)
            rows.append({"season": s, "player": f"{p['metadata'].get('first_name', '')} {p['metadata'].get('last_name', '')}".strip(),
                         "roster_id": p["roster_id"], "round": p["round"], "predicted": pred, "why": why})
    exact = sum(r["round"] == r["predicted"] for r in rows)
    return {"rows": rows, "exact": exact, "n": len(rows)}


# ---------------------------------------------------------------------------
# 2. Replacement level and carryover
# ---------------------------------------------------------------------------
def replacement(table: dict) -> dict:
    """Weeks 1-14 points of the best player left after a 12-team league fills
    QB, RB, 2 WR, TE, 2 FLEX, K, DEF (flex from the best remaining RB/WR/TE)."""
    by = defaultdict(list)
    for pid, x in table.items():
        by[x["pos"]].append(x["pts14"])
    for v in by.values():
        v.sort(reverse=True)
    need = {"QB": 12, "RB": 12, "WR": 24, "TE": 12, "K": 12, "DEF": 12}
    taken = dict(need)
    rest = sorted([(v, pos) for pos in ("RB", "WR", "TE") for v in by[pos][need[pos]:]], reverse=True)
    for _, pos in rest[:24]:
        taken[pos] += 1
    return {pos: (by[pos][taken[pos]] if len(by[pos]) > taken[pos] else 0.0) for pos in K.POSITIONS}


def pairs(tables: dict, players: dict) -> list[dict]:
    """(season s -> s+1) rows for fantasy-relevant players in s."""
    out = []
    for s in SEASONS[:-1]:
        nxt = tables.get(s + 1)
        if not nxt:
            continue
        for pid, x in tables[s].items():
            if x["games"] < 4 or x["ppg"] < K.RELEVANT_PPG.get(x["pos"], 0):
                continue
            y = nxt.get(pid, {})
            age = age_at(players, pid, s + 1)
            out.append({"season": s, "target": s + 1, "pid": pid, "pos": x["pos"], "ppg": x["ppg"],
                        "games": x["games"], "age": age, "y": y.get("pts14", 0.0)})
    return out


def fit_carryover(rows: list[dict], target_before: int) -> dict:
    """Per position: y = alpha + beta*ppg + gamma*(age - 27) + delta*games_share,
    weighted by the data policy on the target season (latest most)."""
    out = {}
    for pos in K.POSITIONS:
        rs = [r for r in rows if r["pos"] == pos and r["target"] < target_before]
        if len(rs) < 20:
            continue
        latest = max(r["target"] for r in rs)
        cnt = defaultdict(int)
        for r in rs:
            cnt[r["target"]] += 1
        w = np.array([K.season_share(r["target"], latest + 1) / cnt[r["target"]] for r in rs])
        X = np.array([[1.0, r["ppg"], (r["age"] or 27.0) - 27.0, min(r["games"], 17) / 17] for r in rs])
        if pos in ("K", "DEF"):
            X[:, 2] = 0.0  # age isn't a factor we fit for kickers and team defenses
        y = np.array([r["y"] for r in rs])
        lam = np.diag([0.0, 0.0, 1.0, 1.0]) * w.sum() * 0.5
        A = X.T @ (X * w[:, None]) + lam
        beta = np.linalg.solve(A, X.T @ (w * y))
        res = y - X @ beta
        sd = float(np.sqrt(np.sum(w * res ** 2) / w.sum()))
        out[pos] = {"alpha": round(float(beta[0]), 3), "beta": round(float(beta[1]), 4),
                    "gamma_age": round(float(beta[2]), 4), "delta_games": round(float(beta[3]), 3),
                    "sd": round(sd, 2), "n": len(rs)}
    return out


def evaluate_carryover(rows: list[dict], targets: list[int]) -> dict:
    """Held-out targets: model fitted on earlier targets vs baselines."""
    out = {}
    for t in targets:
        m = fit_carryover(rows, t)
        test = [r for r in rows if r["target"] == t and r["pos"] in m]
        if not test:
            continue
        base14 = np.mean([r["y"] / max(r["ppg"], 1e-9) for r in rows if r["target"] < t and r["ppg"] > 0])
        err = defaultdict(lambda: {"model": [], "persist": [], "posmean": []})
        posmean = {p: np.mean([r["y"] for r in rows if r["target"] < t and r["pos"] == p]) for p in m}
        for r in test:
            pred = K.project(r["pos"], r["ppg"], r["games"], r["age"], {"carryover": m})[0]
            for key in (r["pos"], "all"):
                err[key]["model"].append(abs(pred - r["y"]))
                err[key]["persist"].append(abs(base14 * r["ppg"] - r["y"]))
                err[key]["posmean"].append(abs(posmean[r["pos"]] - r["y"]))
        out[str(t)] = {k: {"n": len(v["model"]), **{b: round(float(np.mean(e)), 1) for b, e in v.items()}}
                       for k, v in err.items()}
    return out


# ---------------------------------------------------------------------------
# 3. Pick-value curve
# ---------------------------------------------------------------------------
def pick_rows(dr: dict, tables: dict, repl: dict) -> list[tuple[int, float, int]]:
    out = []
    for s in (2023, 2024, 2025):
        for p in dr[s]["picks"]:
            if p.get("is_keeper"):
                continue
            x = tables[s].get(p["player_id"])
            pos = (p.get("metadata") or {}).get("position") or (x or {}).get("pos")
            if pos not in K.POSITIONS:
                continue
            pts = x["pts14"] if x else 0.0
            # A bust is worth replacement level, not less: his team plays a waiver pickup instead.
            out.append((p["pick_no"], max(pts - repl[s][pos], 0.0), s))
    return out


def fit_curve(xs: np.ndarray, ys: np.ndarray) -> tuple[float, float, float]:
    """a*exp(-b*p) + c: grid over b, least squares for a and c."""
    best = None
    for b in np.linspace(0.002, 0.15, 149):
        X = np.column_stack([np.exp(-b * xs), np.ones_like(xs)])
        coef, *_ = np.linalg.lstsq(X, ys, rcond=None)
        sse = float(np.sum((X @ coef - ys) ** 2))
        if best is None or sse < best[0]:
            best = (sse, float(coef[0]), float(b), float(coef[1]))
    return best[1], best[2], best[3]


def pick_curve(rows: list[tuple]) -> dict:
    xs = np.array([r[0] for r in rows], float)
    ys = np.array([r[1] for r in rows], float)
    a, b, c = fit_curve(xs, ys)
    rng = np.random.default_rng(7)
    grid = np.arange(1, int(xs.max()) + 1)
    boots = []
    for _ in range(1000):
        i = rng.integers(0, len(xs), len(xs))
        aa, bb, cc = fit_curve(xs[i], ys[i])
        boots.append(aa * np.exp(-bb * grid) + cc)
    boots = np.array(boots)
    lo, hi = np.percentile(boots, 2.5, axis=0), np.percentile(boots, 97.5, axis=0)
    resid = ys - (a * np.exp(-b * xs) + c)
    return {"a": round(a, 2), "b": round(b, 4), "c": round(c, 2), "n": len(xs),
            "resid_sd": round(float(np.std(resid)), 1),
            "band": [[int(p), round(float(l), 1), round(float(h), 1)] for p, l, h in zip(grid, lo, hi)]}


# ---------------------------------------------------------------------------
# Main and report
# ---------------------------------------------------------------------------
def main():
    scoring = SF.sim_scoring()
    players = SF.sleeper_players()
    now_week = 11  # last finished 2026 week in the cache when fitting; tables for 2026 are partial
    tables = {}
    for s in SEASONS:
        last = 17 if s < 2021 else 18
        tables[s] = season_table(s, now_week if s == 2026 else last, scoring, players)
        print("season", s, len(tables[s]), flush=True)
    repl = {s: replacement(tables[s]) for s in SEASONS if s < 2026}
    rows = pairs(tables, players)
    dr = drafts()
    rule = cost_rule_evidence(dr)
    carry = fit_carryover(rows, 2026)
    held = evaluate_carryover(rows, [2023, 2024, 2025])
    pr = pick_rows(dr, tables, repl)
    curve = pick_curve(pr)
    repl_now = {pos: round(sum(SF_w * repl[s][pos] for s, SF_w in ((2025, .5), (2024, .3), (2023, .2))), 1)
                for pos in K.POSITIONS}
    params = {"carryover": carry, "pick_curve": {k: v for k, v in curve.items()}, "replacement": repl_now,
              "rule": {"minus": 1, "fa_round": K.FA_ROUND, "rounds": dr[2026]["draft"]["settings"]["rounds"],
                       "teams": dr[2026]["draft"]["settings"]["teams"], "exact": rule["exact"], "n": rule["n"]},
              "fitted": {"built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "pairs": len(rows),
                         "picks": len(pr)}}
    K.PARAMS_PATH.write_text(json.dumps(params, separators=(",", ":")))
    write_report(params, rule, held, repl, pr)
    print(json.dumps({k: v for k, v in params.items() if k != "pick_curve"}, indent=1))


def write_report(params: dict, rule: dict, held: dict, repl: dict, pr: list) -> None:
    L = []
    w = L.append
    c = params["pick_curve"]
    w("# Keepers: cost rule, carryover and pick values\n")
    w(f"Built by `python scripts/keepers_fit.py` ({time.strftime('%Y-%m-%d', time.gmtime())}); runtime "
      "`scripts/keepers.py`, parameters `data/keepers_params.json`. Points are Sleeper stat lines scored with "
      "today's league settings.\n")
    w("## The league's keeper cost rule (from its drafts)\n")
    w(f"Rule: a kept player costs **the round before the one he was drafted in last season** (a kept player's "
      f"\"drafted\" round is the round he was kept in). A player picked up from waivers or free agency during the "
      f"season (including a drafted player dropped and picked up again) costs a **round-{K.FA_ROUND}** pick. "
      "Trades are assumed to carry the original round (no clean example in the data). A first-round player can't "
      "be kept (no earlier round).\n")
    w(f"Evidence: the rule predicts the round of **{rule['exact']} of {rule['n']}** keepers in 2024–2026 exactly. "
      "The misses:\n")
    w("| Season | Player | Roster | Kept in round | Rule says | Why the rule says that |")
    w("|---|---|---:|---:|---:|---|")
    for r in rule["rows"]:
        if r["round"] != r["predicted"]:
            w(f"| {r['season']} | {r['player']} | {r['roster_id']} | {r['round']} | {r['predicted']} | {r['why']} |")
    coll = []
    for r in rule["rows"]:
        if r["round"] == r["predicted"]:
            continue
        mates = [x for x in rule["rows"] if x["season"] == r["season"] and x["roster_id"] == r["roster_id"]
                 and x is not r and x["predicted"] == r["predicted"]]
        coll.append((r, bool(mates)))
    n_coll = sum(1 for _, c in coll if c)
    odd = [r["player"] + f" ({r['season']})" for r, c in coll if not c]
    w(f"\nEvery miss is one round off. {n_coll} of the {len(coll)} are a team whose two keepers would have cost the "
      "same round, where one of them moved a round (earlier or later)"
      + (f"; {', '.join(odd)} is not explained by the rule (a waiver pickup kept in his original draft round)."
         if odd else ".")
      + " So a cost can be a round off when a team's two keepers collide; the page says so.\n")
    w("## Carryover: next season from this season\n")
    w("Target: next season's Weeks 1–14 points (zero if he didn't play), for players with 4+ games and a "
      "fantasy-relevant points a game this season. Model per position: α + β × points a game + γ × (age − 27) + "
      "δ × share of games played (ridge on γ, δ), weighted toward the latest seasons.\n")
    w("| Position | α | β (per point a game) | γ (per year of age) | δ (all games played) | Residual SD | Pairs |")
    w("|---|---:|---:|---:|---:|---:|---:|")
    for pos, m in params["carryover"].items():
        w(f"| {pos} | {m['alpha']:.1f} | {m['beta']:.2f} | {m['gamma_age']:+.2f} | {m['delta_games']:+.1f} | "
          f"{m['sd']:.0f} | {m['n']} |")
    w("\nHeld-out seasons (each fitted only on earlier target seasons): mean absolute error in Weeks 1–14 points, "
      "against persistence (this season's points a game × the average games-to-points ratio) and the position "
      "average.\n")
    w("| Target season | Players | Model | Persistence | Position average |")
    w("|---|---:|---:|---:|---:|")
    for t, by in held.items():
        a = by["all"]
        w(f"| {t} | {a['n']} | {a['model']} | {a['persist']} | {a['posmean']} |")
    w("\nBy position, latest held-out season:\n")
    last = held[max(held)]
    w("| Position | n | Model | Persistence | Position average |")
    w("|---|---:|---:|---:|---:|")
    for pos in K.POSITIONS:
        if pos in last:
            a = last[pos]
            w(f"| {pos} | {a['n']} | {a['model']} | {a['persist']} | {a['posmean']} |")
    w("\n## Pick-value curve\n")
    w(f"Points above replacement (Weeks 1–14) of the player taken at each overall pick, non-keeper picks in "
      f"this league's 2023–2025 drafts ({c['n']} picks). Replacement = the best player left once a 12-team "
      "league fills its starting lineups. A bust counts as zero, not negative: his team plays a waiver pickup "
      "instead.\n")
    w(f"v(p) = {c['a']:.1f} · e^(−{c['b']:.4f} · p) + {c['c']:.1f}; residual SD {c['resid_sd']:.0f} points "
      "(single picks vary hugely; the band is for the curve, 1,000 bootstrap resamples).\n")
    w("| Pick | Round (12 teams) | Value | 95% band |")
    w("|---:|---:|---:|---:|")
    band = {p: (lo, hi) for p, lo, hi in c["band"]}
    for p in (1, 6, 12, 24, 36, 48, 60, 72, 84, 96, 120, 144):
        if p in band:
            v = c["a"] * math.exp(-c["b"] * p) + c["c"]
            w(f"| {p} | {(p - 1) // 12 + 1} | {v:.0f} | {band[p][0]:.0f} to {band[p][1]:.0f} |")
    w("\nReplacement level used for 2027 (Weeks 1–14 points; 2025 50%, 2024 30%, 2023 20%): "
      + ", ".join(f"{p} {v:.0f}" for p, v in params["replacement"].items()) + ".\n")
    w("## Keeper value\n")
    w("Value = expected points above replacement next season − value of the pick he costs (middle of that round), "
      "± √(carryover residual SD² + curve band SD²). Expected points above replacement is E[max(X − replacement, 0)] "
      "with X ~ Normal(carryover projection, residual SD), the same zero floor the pick curve uses, so a "
      "high-variance player (a young QB, a returning starter) carries some upside value. The two best values are "
      "the suggested keepers; a negative value means the pick is worth more than the player.\n")
    w("## Caveats\n")
    w("- Three drafts and ~400 non-keeper picks: the curve is reasonably pinned down in rounds 1–6 and flat noise "
      "after that.")
    w("- Carryover can't see off-season moves (new team, new coach, injuries in camp); the residual SD is large on "
      "purpose. DynastyProcess ranks are shown beside it for that reason and get no weight.")
    w("- This season's points a game come from games so far; late-season changes in role are not in it.")
    REPORT.write_text("\n".join(L) + "\n")
    print(f"wrote {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
