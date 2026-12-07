"""research_odds_cover.py: does covering a sitting starter with his best bench player (sim.attach_covers)
keep the matchup odds calibrated? Offline, read-only on the main checkout's .cache (no network, no writes).

    python scripts/research_odds_cover.py [--cache DIR] [--n 4000] [--out FILE.json]

Every league matchup of 2023-2026 (weeks 2-14; 2026 to the last week with point-in-time board
projections, .cache/sim_proj.json). Each player: the board's walk-forward value if he plays and his
injury-report chance (sim_fit rows), distributions sim.fit on earlier weeks only. Outcomes: the
teams' points rescored with today's settings (sim_fit.team_points).

Two kinds of lineup, each before and after:
- final: the starters Sleeper kept (after the managers' swaps): before = today's matchup path
  (lineup_dnp_factor), after = attach_covers from the rest of the roster.
- pre-news: each roster's best lineup on its raw expected points (league_sim.best_lineup's rule, the
  lineup a manager sets before the news): before = no cover with the factor (today's matchup path
  for a set lineup), before_raw = no cover on the raw chance (today's league-odds path), after = cover.
Scores: Brier and log loss of head-to-head, Brier of beating the median (both teams), paired
differences with SEs clustered by matchup, and the subset with a starter in doubt (chance < 95%)."""
from __future__ import annotations

import argparse
import gzip
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import lineup as LU  # noqa: E402
import sim  # noqa: E402
import sim_fit as SF  # noqa: E402
import status as AV  # noqa: E402

LEAGUES = {**SF.LEAGUES, 2026: None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=str(HERE.parent / ".cache"), help="a checkout's .cache (its parent holds data/)")
    ap.add_argument("--n", type=int, default=4000)
    ap.add_argument("--out")
    args = ap.parse_args()
    cache = Path(args.cache)
    root = cache.parent
    proj = json.loads((cache / "sim_proj.json").read_text())
    raw = []
    for y in range(2020, 2026):
        raw.extend(json.loads(gzip.decompress((root / "data" / "training" / f"rows_{y}.json.gz").read_bytes())))
    w = 2
    while (cache / f"matrix_rows_2026_{w:02d}.json").exists():
        raw.extend(json.loads((cache / f"matrix_rows_2026_{w:02d}.json").read_text()))
        w += 1
    rows = SF.attach(raw, proj)
    have = {(r["season"], r["week"]) for r in rows}
    base = json.loads((root / "data" / "sim_params.json").read_text())
    players = json.loads((cache / "sleeper_players.json").read_text())
    opp = {}
    import csv
    with (cache / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            if g["game_type"] == "REG":
                s, wk = int(g["season"]), int(g["week"])
                opp[(s, wk, g["home_team"])] = g["away_team"]
                opp[(s, wk, g["away_team"])] = g["home_team"]
    cfg = json.loads((root / "config.json").read_text())
    acc = defaultdict(lambda: defaultdict(list))   # variant -> metric -> per-matchup values
    meta = []
    for season in (2023, 2024, 2025, 2026):
        lid = LEAGUES[season] or cfg["league_id"]
        league = json.loads((cache / f"sim_league_{lid}.json").read_text())
        slots = LU.starting_slots(league["roster_positions"])
        settings = league.get("settings") or {}
        for wk in range(2, 15):
            if (season, wk) not in have:
                continue
            f = (cache / f"sleeper_league_{lid}_matchups_{wk}.json") if season == 2026 else (cache / f"sim_matchups_{season}_{wk}.json")
            if not f.exists():
                continue
            games = json.loads(f.read_text())
            params = sim.fit(rows, season, wk)
            params.update(spread=base.get("spread", {}), corr=base.get("corr", {}),
                          lineup_dnp_factor=base.get("lineup_dnp_factor", 1.0))
            by_id = {r["sleeper_id"]: r for r in rows if r["season"] == season and r["week"] == wk}
            fb = {}

            def inp(pid):
                r = by_id.get(pid)
                if r:
                    return {"id": pid, "pos": r["pos"], "team": r["team"], "opp": opp.get((season, wk, r["team"])),
                            "proj": r["proj"], "p_play": r["p_play"]}
                return None

            teams = {}
            for m in games:
                starters = m.get("starters") or []
                pts = SF.team_points(m, by_id)
                roster = [x for x in (m.get("players") or []) if x]
                fin = []
                for i, pid in enumerate(starters):
                    x = inp(pid) if pid and pid != "0" else None
                    if x:
                        x["slot"] = slots[i] if len(starters) == len(slots) else None
                        fin.append(x)
                bench_f = [x for x in (inp(p) for p in roster if p not in starters) if x and AV.sub_sound(None, x["p_play"])]
                # Pre-news: the best lineup on raw expected points (league_sim.best_lineup's rule).
                cand = [x for x in (inp(p) for p in roster) if x]
                means = [sim._expected(dict(x), params) for x in cand]
                picks = LU.pick(slots, [x["pos"] for x in cand], means)
                pre = []
                for j in LU.fill_order(slots):
                    if picks[j] >= 0 and means[picks[j]] > 0:
                        pre.append(dict(cand[picks[j]], slot=slots[j]))
                on = {x["id"] for x in pre}
                bench_p = [x for x in cand if x["id"] not in on and AV.sub_sound(None, x["p_play"])]
                teams[m["roster_id"]] = {"m": m, "pts": pts, "fin": fin, "bench_f": bench_f, "pre": pre, "bench_p": bench_p}
            if not teams:
                continue

            def variant(kind, cover, raw_pp=False):
                out = {}
                for rid, t in teams.items():
                    lu = [dict(x) for x in t[kind]]
                    if cover:
                        sim.attach_covers(lu, [dict(b) for b in t["bench_f" if kind == "fin" else "bench_p"]], params, settings)
                    elif raw_pp:
                        for x in lu:
                            x["cover"] = True        # raw chance, no cover (the league-odds path)
                    out[rid] = lu
                return out

            variants = {"final_before": variant("fin", False), "final_after": variant("fin", True),
                        "pre_before": variant("pre", False), "pre_before_raw": variant("pre", False, raw_pp=True),
                        "pre_after": variant("pre", True)}
            med = statistics.median(t["pts"] for t in teams.values())
            by_match = defaultdict(list)
            for rid, t in teams.items():
                if t["m"].get("matchup_id"):
                    by_match[t["m"]["matchup_id"]].append(rid)
            for mid, rids in sorted(by_match.items()):
                if len(rids) != 2:
                    continue
                a, b = rids
                ya = 1.0 if teams[a]["pts"] > teams[b]["pts"] else 0.0 if teams[a]["pts"] < teams[b]["pts"] else 0.5
                doubt_f = any(x["p_play"] < AV.IN_DOUBT_P for r in (a, b) for x in teams[r]["fin"])
                doubt_p = any(x["p_play"] < AV.IN_DOUBT_P for r in (a, b) for x in teams[r]["pre"])
                meta.append({"season": season, "week": wk, "doubt_final": doubt_f, "doubt_pre": doubt_p})
                for name, lus in variants.items():
                    res = sim.simulate_matchup(lus[a], lus[b], list(lus.values()), n=args.n, seed=7, params=params)
                    p = res["win_prob"]
                    pc = min(max(p, 1e-3), 1 - 1e-3)
                    acc[name]["brier"].append((p - ya) ** 2)
                    acc[name]["logloss"].append(-(ya * math.log(pc) + (1 - ya) * math.log(1 - pc)))
                    mb = 0.0
                    for key, r in (("beat_median_prob", a), ("their_beat_median_prob", b)):
                        mb += (res[key] - (1.0 if teams[r]["pts"] > med else 0.0)) ** 2
                    acc[name]["median_brier"].append(mb / 2)
                    acc[name]["bias"].append(((res["my_mean"] - teams[a]["pts"]) + (res["their_mean"] - teams[b]["pts"])) / 2)
            print(f"{season} W{wk}: {len(meta)} matchups", flush=True)
    out = summarise(acc, meta)
    print(json.dumps(out, indent=1))
    if args.out:
        Path(args.out).write_text(json.dumps({"summary": out, "per_matchup": {k: dict(v) for k, v in acc.items()},
                                              "meta": meta}))


def _diff(a, b, idx):
    d = [a[i] - b[i] for i in idx]
    if len(d) < 2:
        return None
    mu = sum(d) / len(d)
    se = statistics.stdev(d) / math.sqrt(len(d))
    return {"diff": round(mu, 5), "se": round(se, 5), "z": round(mu / se, 2) if se else None}


def summarise(acc, meta):
    n = len(meta)
    out = {"matchups": n, "with_doubt_final": sum(m["doubt_final"] for m in meta),
           "with_doubt_pre": sum(m["doubt_pre"] for m in meta)}
    subsets = {"all": list(range(n)), "doubt_final": [i for i, m in enumerate(meta) if m["doubt_final"]],
               "doubt_pre": [i for i, m in enumerate(meta) if m["doubt_pre"]],
               "2026": [i for i, m in enumerate(meta) if m["season"] == 2026]}
    for name, v in acc.items():
        out[name] = {k: round(sum(x) / n, 4) for k, x in v.items()}
    for after, befores in (("final_after", ["final_before"]), ("pre_after", ["pre_before", "pre_before_raw"])):
        for before in befores:
            sub = "doubt_final" if after.startswith("final") else "doubt_pre"
            for sname in ("all", sub, "2026"):
                idx = subsets[sname]
                out[f"{after} - {before} [{sname}, n={len(idx)}]"] = {
                    k: _diff(acc[after][k], acc[before][k], idx) for k in ("brier", "logloss", "median_brier", "bias")}
    return out


if __name__ == "__main__":
    main()
