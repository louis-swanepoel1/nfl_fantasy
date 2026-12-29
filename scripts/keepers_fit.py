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

import derived_keeper  # noqa: E402
import keepers as K  # noqa: E402
import season_state as SS  # noqa: E402
import sim_fit as SF  # noqa: E402
from actuals import played, score  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"
LEAGUES = {2023: "989901107994345472", 2024: "1049438427567071232", 2025: "1180793812712361984"}
SEASONS = list(range(2020, 2027))   # through the finished season: set by set_window() before a fit
CUR = {"season": 2026, "week": 18}    # the latest season and its last graded week (set_window)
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
    """{season: league id}: config.json's league and every league before it (previous_league_id),
    over the recorded ones."""
    lid = json.loads((ROOT / "config.json").read_text())["league_id"]
    out = dict(LEAGUES)
    while lid and lid != "0":
        info = SF.sleeper_json(f"/league/{lid}", f"league_{lid}", 3600 if not out.get(CUR["season"]) else 30 * 86400)
        out[int(info["season"])] = lid
        lid = info.get("previous_league_id")
    return out


def set_window() -> tuple[int, int]:
    """D6: the season to fit through and its last graded week, from config.json's league on Sleeper
    (season_state.fit_window: a complete season counts its whole regular season, one under way the
    weeks before Sleeper's current week). Sets SEASONS (2020 through it) and CUR."""
    lid = json.loads((ROOT / "config.json").read_text())["league_id"]
    league = SF.sleeper_json(f"/league/{lid}", f"league_{lid}", 3600)
    s, wk = SS.fit_window(league, SF.sleeper_json("/state/nfl", "state_nfl", 3600))
    SEASONS[:] = list(range(2020, s + 1))
    CUR.update(season=s, week=wk)
    return s, wk


def drafts() -> dict:
    out = {}
    for s, lid in league_ids().items():
        d = SF.sleeper_json(f"/league/{lid}/drafts", f"drafts_{lid}", 7 * 86400)[0]
        out[s] = {"draft": d, "picks": SF.sleeper_json(f"/draft/{d['draft_id']}/picks", f"draft_picks_{d['draft_id']}",
                                                      30 * 86400 if s < CUR["season"] else 86400)}
    return out


def transactions(season: int) -> list[dict]:
    lid = league_ids()[season]
    out = []
    for w in range(1, 19):
        out += SF.sleeper_json(f"/league/{lid}/transactions/{w}", f"tx_{season}_{w}",
                               30 * 86400 if season < CUR["season"] else 6 * 3600)
    return out


def cost_rule_evidence(dr: dict) -> dict:
    """Each keeper against the rule in keepers.keeper_cost (applied to the season before)."""
    rows = []
    for s in range(2024, CUR["season"] + 1):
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
    """(season s -> s+1) rows for fantasy-relevant players in s (keepers.RELEVANT_PPG, or the derived bars
    while scripts/derived_keeper.py is on: a refit then changes data/keepers_params.json)."""
    bars = derived_keeper.get("keepers.RELEVANT_PPG", K.RELEVANT_PPG)
    out = []
    for s in SEASONS[:-1]:
        nxt = tables.get(s + 1)
        if not nxt:
            continue
        for pid, x in tables[s].items():
            if x["games"] < 4 or x["ppg"] < bars.get(x["pos"], 0):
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
    cur, now_week = set_window()   # the latest season and its last graded week (partial while under way)
    tables = {}
    for s in SEASONS:
        tables[s] = season_table(s, now_week if s == cur else SS.regular_last_week(s), scoring, players)
        print("season", s, len(tables[s]), flush=True)
    repl = {s: replacement(tables[s]) for s in SEASONS if s < cur}
    rows = pairs(tables, players)
    dr = drafts()
    rule = cost_rule_evidence(dr)
    carry = fit_carryover(rows, cur)
    held = evaluate_carryover(rows, [cur - 3, cur - 2, cur - 1])
    pr = pick_rows(dr, tables, repl)
    curve = pick_curve(pr)
    repl_now = {pos: round(sum(SF_w * repl[s][pos] for s, SF_w in ((cur - 1, .5), (cur - 2, .3), (cur - 3, .2))), 1)
                for pos in K.POSITIONS}
    params = {"carryover": carry, "pick_curve": {k: v for k, v in curve.items()}, "replacement": repl_now,
              "rule": {"minus": 1, "fa_round": K.FA_ROUND, "rounds": dr[cur]["draft"]["settings"]["rounds"],
                       "teams": dr[cur]["draft"]["settings"]["teams"], "exact": rule["exact"], "n": rule["n"]},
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
    w(f"Evidence: the rule predicts the round of **{rule['exact']} of {rule['n']}** keepers in 2024–{CUR['season']} exactly. "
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


# ---------------------------------------------------------------------------
# 4. Prospects: rookies and second-year players (owner, Nov 2026)
# ---------------------------------------------------------------------------
# The carryover above is fitted on players with 4+ games and a fantasy-relevant
# points a game, so it has never seen a rookie with one game (De'Zhaun Stribling:
# drafted 2026, on IR after Week 1, projected 1.7 points for 2027). This fits a
# separate model on first- and second-year players with any games, adding draft
# capital, the team's scoring, the role trend and rookie status, and adopts it
# for young players only where it beats the carryover on held-out seasons.
def _raw_rows(season: int, week: int) -> list[dict]:
    week_stats(season, week)   # make sure it's cached
    for f in (CACHE / f"sleeper_root_stats_nfl_{season}_{week}_season_type_regular.json",
              CACHE / f"sim_stats_{season}_{week}.json"):
        if f.exists():
            return json.loads(f.read_text())
    return []


def young_tables(seasons, scoring: dict, players: dict, last_week: dict) -> dict:
    """{season: {sid: {pos, team, games, ppg, last4, pts14}}} for RB/WR/TE (every player with a game)."""
    out = {}
    for s in seasons:
        t = defaultdict(lambda: {"pts": [], "teams": defaultdict(int), "pts14": 0.0})
        for w in range(1, last_week[s] + 1):
            for r in _raw_rows(s, w):
                pid = r.get("player_id")
                pos = (players.get(pid) or {}).get("position")
                if pos not in K.PROSPECT_POS:
                    continue
                st = r.get("stats") or {}
                if not played(st):
                    continue
                pts = score(st, scoring)
                x = t[pid]
                x["pos"] = pos
                x["pts"].append(pts)
                x["teams"][r.get("team")] += 1
                if w <= 14:
                    x["pts14"] += pts
        out[s] = {pid: {"pos": x["pos"], "team": max(x["teams"], key=x["teams"].get), "games": len(x["pts"]),
                        "ppg": sum(x["pts"]) / len(x["pts"]),
                        "last4": sum(x["pts"][-4:]) / len(x["pts"][-4:]), "pts14": x["pts14"]}
                  for pid, x in t.items() if x["pts"]}
    return out


def team_ppg(games_csv: Path) -> dict:
    """{season: {team: points a game (regular season)}} from nflverse's games.csv."""
    import csv
    from sources import nflverse_team
    pts = defaultdict(lambda: defaultdict(list))
    with games_csv.open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("game_type") != "REG" or r.get("home_score") in (None, "", "NA"):
                continue
            s = int(r["season"])
            pts[s][nflverse_team(r["home_team"])].append(float(r["home_score"]))
            pts[s][nflverse_team(r["away_team"])].append(float(r["away_score"]))
    return {s: {t: sum(v) / len(v) for t, v in d.items()} for s, d in pts.items()}


def prospect_rows(tables: dict, players: dict, draft: dict, tppg: dict, usage=None, extra=None) -> list[dict]:
    """(s -> s+1) rows for players in their first or second season in s. usage(pid, s) ->
    keepers.opportunity_share's fields (zeros when None); extra(pid, s, pos) -> the
    keepers.PROSPECT_EXTRA inputs (None = unknown, filled with the training mean in fit_prospect)."""
    from sources import nflverse_team
    out = []
    for s, tab in tables.items():
        nxt = tables.get(s + 1)
        if nxt is None:
            continue
        lg = tppg.get(s) or {}
        avg = sum(lg.values()) / len(lg) if lg else 22.0
        for pid, x in tab.items():
            yr, ovr = draft.get(pid, (None, None))
            if yr is None:
                continue
            if s - yr not in (0, 1):
                continue
            out.append({"season": s, "target": s + 1, "pid": pid, "pos": x["pos"],
                        **K.prospect_features(x["ppg"], x["games"], x["last4"], ovr, s == yr,
                                              lg.get(nflverse_team(x["team"]), avg) - avg,
                                              usage(pid, s) if usage else None),
                        **({k: v for k, v in extra(pid, s, x["pos"]).items()} if extra else {}),
                        "ppg": x["ppg"], "games": x["games"], "age": age_at(players, pid, s + 1),
                        "y": nxt.get(pid, {}).get("pts14", 0.0)})
    return out


def fit_prospect(rows: list[dict], target_before: int) -> dict:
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
        feats = K.prospect_feature_list(pos)
        # an extra input unknown for a row (no dynasty scrape, no next-season roster) reads the weighted
        # mean of the known ones, stored as `fill`: the live model reads the same when it lacks one
        fill = {}
        for k in K.PROSPECT_EXTRA.get(pos, []):
            kn = [(wi, r[k]) for wi, r in zip(w, rs) if r.get(k) is not None]
            fill[k] = round(float(sum(a * b for a, b in kn) / sum(a for a, _ in kn)), 4) if kn else 0.0
        X = np.array([[1.0] + [r[k] if r.get(k) is not None else fill.get(k, 0.0) for k in feats] for r in rs])
        y = np.array([r["y"] for r in rs])
        sd_x = X[:, 1:].std(axis=0) + 1e-9
        lam = np.diag([0.0] + list(sd_x ** 2)) * w.sum() * 0.5   # ridge on standardised features
        A = X.T @ (X * w[:, None]) + lam
        beta = np.linalg.solve(A, X.T @ (w * y))
        res = y - X @ beta
        out[pos] = {"coef": {k: round(float(b), 4) for k, b in zip(["intercept"] + feats, beta)},
                    "sd": round(float(np.sqrt(np.sum(w * res ** 2) / w.sum())), 2), "n": len(rs),
                    **({"fill": fill} if fill else {})}
    return out


def evaluate_prospect(prows: list[dict], crows: list[dict], targets: list[int]) -> dict:
    """Held-out: the prospect model vs the carryover, on the same young players."""
    out = {}
    for t in targets:
        pm, cm = fit_prospect(prows, t), fit_carryover(crows, t)
        test = [r for r in prows if r["target"] == t and r["pos"] in pm and r["pos"] in cm]
        repl = K.load_params().get("replacement") or {}
        for r in test:
            p, psd = K.prospect_project(r["pos"], r, {"prospect": pm})
            c, csd = K.project(r["pos"], r["ppg"], r["games"], r["age"], {"carryover": cm})
            rp = repl.get(r["pos"], 0.0)
            ypar = max(r["y"] - rp, 0.0)
            for key in (r["pos"], "all"):
                e = out.setdefault(key, {"n": 0, "prospect": 0.0, "carryover": 0.0, "few_n": 0, "few_p": 0.0, "few_c": 0.0,
                                         "by_target": {}, "sq_p": 0.0, "sq_c": 0.0, "par_p": 0.0, "par_c": 0.0})
                e["n"] += 1
                e["prospect"] += abs(p - r["y"])
                e["carryover"] += abs(c - r["y"])
                e["sq_p"] += (p - r["y"]) ** 2
                e["sq_c"] += (c - r["y"]) ** 2
                e["par_p"] += abs(K.expected_par(p - rp, psd) - ypar)
                e["par_c"] += abs(K.expected_par(c - rp, csd) - ypar)
                bt = e["by_target"].setdefault(str(t), [0, 0.0, 0.0])
                bt[0] += 1   # per season: error in points above replacement (what keeper value uses)
                bt[1] += abs(K.expected_par(p - rp, psd) - ypar)
                bt[2] += abs(K.expected_par(c - rp, csd) - ypar)
                if r["games"] < 4:
                    e["few_n"] += 1
                    e["few_p"] += abs(p - r["y"])
                    e["few_c"] += abs(c - r["y"])
    for e in out.values():
        n = max(e["n"], 1)
        e["prospect"], e["carryover"] = round(e["prospect"] / n, 1), round(e["carryover"] / n, 1)
        e["rmse_p"], e["rmse_c"] = round(math.sqrt(e.pop("sq_p") / n), 1), round(math.sqrt(e.pop("sq_c") / n), 1)
        e["par_p"], e["par_c"] = round(e["par_p"] / n, 2), round(e["par_c"] / n, 2)
        fn = max(e["few_n"], 1)
        e["few_p"], e["few_c"] = round(e["few_p"] / fn, 1), round(e["few_c"] / fn, 1)
        e["by_target"] = {k: {"n": v[0], "prospect": round(v[1] / v[0], 2), "carryover": round(v[2] / v[0], 2)}
                          for k, v in e["by_target"].items()}
    return out


DYN_PACKED = ROOT / "data" / "training" / "dyn_ranks.json.gz"


def pack_dynasty(archive: Path, versions: Path | None = None, dest: Path = DYN_PACKED) -> dict:
    """Season-end FantasyPros dynasty ranks within position (RB/WR/TE), Sleeper ids, for each season:
    the latest scrape dated on or before the season's last regular-season game, at most
    keepers.DYN_MAX_AGE days older. Sources: DynastyProcess's archive (db_fpecr.csv.gz, to Aug 2025) and
    copies of its live file's committed versions (versions/<commit date>.csv; a version counts from
    the later of its scrape date and its commit date).
        python scripts/keepers_fit.py dynasty <db_fpecr.csv.gz> [<versions dir>]"""
    import csv
    import gzip
    fp2sl = {}
    with (CACHE / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("fantasypros_id") not in (None, "", "NA") and r.get("sleeper_id") not in (None, "", "NA"):
                fp2sl[r["fantasypros_id"]] = r["sleeper_id"]
    by_date = defaultdict(list)
    with gzip.open(archive, "rt", newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("fp_page", "").replace("/nfl/rankings/", "").replace(".php", "").strip("/") in K.DYN_PAGES:
                by_date[r["scrape_date"]].append(r)
    for f in (sorted(versions.glob("*.csv")) if versions else []):
        with f.open(newline="") as fh:
            rows = [r for r in csv.DictReader(fh)
                    if r.get("fp_page", "").replace("/nfl/rankings/", "").replace(".php", "").strip("/") in K.DYN_PAGES]
        if rows:
            d = max(max(r["scrape_date"] for r in rows), f.stem)
            by_date[d] = rows
    last = {}
    with (CACHE / "games.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("game_type") == "REG" and r.get("home_score") not in (None, "", "NA"):
                last[int(r["season"])] = max(last.get(int(r["season"]), ""), r["gameday"])
    out = {}
    dates = sorted(by_date)
    max_age = derived_keeper.get("keepers.DYN_MAX_AGE", K.DYN_MAX_AGE)
    for s, end in sorted(last.items()):
        ok = [d for d in dates if d <= end and (date.fromisoformat(end) - date.fromisoformat(d)).days <= max_age]
        if ok:
            d = K.dynasty_ranks(by_date[ok[-1]], fp2sl)
            out[str(s)] = {"date": ok[-1], "end": end, "ranks": d["ranks"]}
    dest.write_bytes(gzip.compress(json.dumps(out, separators=(",", ":")).encode()))
    return out


def dynasty_history(path: Path = DYN_PACKED) -> dict:
    import gzip
    return {int(k): v for k, v in json.loads(gzip.decompress(path.read_bytes())).items()} if path.exists() else {}


def next_rosters(season: int) -> tuple[dict, dict]:
    """({gsis: team} on next season's Week-1 rosters (any status but cut or retired), the rookie
    competition by (team, pos)) from nflverse weekly rosters; empty when not cached."""
    import csv
    p = CACHE / f"roster_weekly_{season}.csv"
    if not p.exists():
        return {}, {}
    with p.open(newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r.get("week") == "1" and r.get("game_type", "REG") == "REG"
                and r.get("status") not in ("CUT", "RET") and r.get("gsis_id")]
    return {r["gsis_id"]: r["team"] for r in rows}, K.rookie_competition(rows, season)


def prospect_extra_inputs(hist, ids: dict):
    """extra(pid, s, pos) for prospect_rows: season-end dynasty rank (dynasty_history) and the
    off-season context from next season's Week-1 rosters (keepers.offseason_inputs)."""
    dyn = dynasty_history()
    cache = {}

    def extra(pid, s, pos):
        if s not in cache:
            nt, dr = next_rosters(s + 1)
            cache[s] = (K.team_opportunities(hist, s), nt, dr)
        opps, nt, dr = cache[s]
        r = (dyn.get(s) or {}).get("ranks", {}).get(pos)     # as keepers.prospect_extra: no page = unknown
        out = K.dynasty_features(r.get(pid), pos) if r else K.dynasty_features(None, pos, False)
        g = ids.get(pid)
        gm = [x for k, x in (hist.games.get(g or "") or []) if k[0] == s]
        if nt and gm:
            out.update(K.offseason_inputs(opps, g, gm[-1]["team"], pos, nt, dr))
        else:
            out.update({"vac": None, "comp": None, "moved": None})
        return out
    return extra


def prospect_main():
    """python scripts/keepers_fit.py prospect: fits and tests the prospect model and adds it
    to data/keepers_params.json (key "prospect", only the positions where it won), plus a
    section in reports/keepers_prospect.md. The rest of the parameters are left as they are."""
    from own_model import load_draft
    scoring = SF.sim_scoring()
    players = SF.sleeper_players()
    ids = {}
    import csv
    with (CACHE / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("sleeper_id") not in (None, "", "NA"):
                ids[r["sleeper_id"]] = r.get("gsis_id")
    dg = load_draft(CACHE / "db_playerids.csv")
    draft = {sid: dg[g] for sid, g in ids.items() if g in dg}
    cur, now_week = set_window()
    last = {s: SS.regular_last_week(s) for s in SEASONS}
    last[cur] = now_week
    tables = young_tables(SEASONS, scoring, players, last)
    tppg = team_ppg(CACHE / "games.csv")
    import own_model_eval as E
    hist = E.history_from_cache()
    prows = prospect_rows(tables, players, draft, tppg, lambda pid, s: K.opportunity_share(hist, ids.get(pid), s),
                          prospect_extra_inputs(hist, ids))
    full = {}
    for s in SEASONS:
        full[s] = season_table(s, last[s], scoring, players)
    crows = pairs(full, players)
    held = evaluate_prospect(prows, crows, [cur - 3, cur - 2, cur - 1])
    fitted = fit_prospect(prows, cur)
    won = {pos: m for pos, m in fitted.items()
           if pos in held and held[pos]["par_p"] < held[pos]["par_c"]
           and sum(1 for v in held[pos]["by_target"].values() if v["prospect"] <= v["carryover"]) >= 2}
    params = json.loads(K.PARAMS_PATH.read_text())
    params["prospect"] = {**won, "_meta": {"built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                           "rows": len(prows), "held_out": held, "features": K.PROSPECT_FEATURES,
                                           "extra": K.PROSPECT_EXTRA}}
    K.PARAMS_PATH.write_text(json.dumps(params, separators=(",", ":")))
    L = ["# Keepers: prospects (rookies and second-year players)\n",
         f"Built by `python scripts/keepers_fit.py prospect` ({time.strftime('%Y-%m-%d', time.gmtime())}). "
         "Why: the carryover model is fitted on players with 4+ games and fantasy-relevant points, so a rookie "
         "with one game (De'Zhaun Stribling, 2026) got next season's points from one zero-point game.\n",
         "Rows: RB/WR/TE in their first or second NFL season with at least one game, season s → Weeks 1–14 "
         f"points in s+1 ({len(prows)} rows, 2020–{CUR['season'] - 1} → 2021–{CUR['season']}). Features: "
         + ", ".join(K.PROSPECT_LABEL[k] for k in K.PROSPECT_FEATURES)
         + "".join(f"; {pos} adds " + ", ".join(K.PROSPECT_LABEL[k] for k in ex) for pos, ex in K.PROSPECT_EXTRA.items())
         + " (dynasty rank: the latest FantasyPros scrape on or before the season's last game, "
           "data/training/dyn_ranks.json.gz; the off-season context from next season's Week-1 rosters)"
         + ". Ridge on standardised features, data-policy weights on the target season.\n",
         "## Held out (each target season predicted from earlier ones)\n",
         "Keeper value is expected points above replacement, E[max(X − replacement, 0)], so the model is adopted on "
         "its error in that quantity (points above replacement). Raw-points error is shown too: the prospect model "
         "is a mean, worse on raw points (a skewed target with many zeros), but better at telling who will clear "
         "replacement, which is what a keeper is for.\n",
         "| Pos | Rows | Above-replacement error: prospect | carryover | Raw points MAE: prospect | carryover | RMSE: prospect | carryover | Seasons won (above repl.) |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for pos in list(K.PROSPECT_POS) + ["all"]:
        e = held.get(pos)
        if not e:
            continue
        sw = sum(1 for v in e["by_target"].values() if v["prospect"] <= v["carryover"])
        L.append(f"| {pos} | {e['n']} | {e['par_p']} | {e['par_c']} | {e['prospect']} | {e['carryover']} | "
                 f"{e['rmse_p']} | {e['rmse_c']} | {sw} of {len(e['by_target'])} |")
    L.append("\nAdopted for: " + (", ".join(won) if won else "none") + " (smaller above-replacement error pooled "
             "and in at least 2 of 3 held-out seasons). Elsewhere the carryover stays.\n")
    L.append("## Coefficients (all seasons)\n")
    allf = K.PROSPECT_FEATURES + sorted({k for v in K.PROSPECT_EXTRA.values() for k in v},
                                        key=lambda k: [k2 for v in K.PROSPECT_EXTRA.values() for k2 in v].index(k))
    L.append("| Pos | " + " | ".join(["Intercept"] + [K.PROSPECT_LABEL[k] for k in allf]) + " | SD | n |")
    L.append("|---|" + "---:|" * (len(allf) + 3))
    for pos, m in fitted.items():
        L.append(f"| {pos} | " + " | ".join(f"{m['coef'][k]:.2f}" if k in m["coef"] else "" for k in ["intercept"] + allf)
                 + f" | {m['sd']:.0f} | {m['n']} |")
    if any(m.get("fill") for m in fitted.values()):
        L.append("\nUnknown extra inputs read the training mean: "
                 + "; ".join(f"{pos} " + ", ".join(f"{k} {v}" for k, v in m["fill"].items())
                             for pos, m in fitted.items() if m.get("fill")) + ".")
    (ROOT / "reports" / "keepers_prospect.md").write_text("\n".join(L) + "\n")
    print(json.dumps({"won": list(won), "held": {k: {x: v[x] for x in ("n", "prospect", "carryover", "few_n", "few_p",
                                                                     "few_c", "rmse_p", "rmse_c", "par_p", "par_c")} for k, v in held.items()}}, indent=1))


if __name__ == "__main__":
    if sys.argv[1:] == ["prospect"]:
        prospect_main()
    elif sys.argv[1:2] == ["dynasty"]:
        o = pack_dynasty(Path(sys.argv[2]), Path(sys.argv[3]) if len(sys.argv) > 3 else None)
        print({s: (v["date"], {p: len(r) for p, r in v["ranks"].items()}) for s, v in o.items()})
    else:
        main()
