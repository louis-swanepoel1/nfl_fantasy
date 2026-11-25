"""Backtest of the lineup-impact bids (scripts/bid_value.py) on this league's
2023-2026 waiver claims, walk-forward. Offline (cached Sleeper data; ~1 minute).

    python scripts/bid_value_eval.py        # writes reports/bid_value.json

For every winning claim, from the claimer's point of view at that moment:
  - roster: the claimer's roster that week, without the player he added (and with
    the player he dropped);
  - projections: Sleeper's projection for the claim week, scored with the league's
    settings (dated before the games); later weeks hold it flat (byes from the
    schedule). Nothing after the claim week is used;
  - money: the claimer's FAAB left then; playoff chance one half (6 of 12 teams);
  - market: comparable winning bids strictly before the claim (bid_value.market_before).
Outcomes come afterwards from the league's own matchups: did he start for that team
(this week, the next three, the rest of the season) and the lineup points he added
over the best bench player at his slot. "Would have won": the new bid beats every
other team's bid on him in that run (failed claims), or nobody else bid.

Also: the dollar baseline (what FAAB bought in this league: starts, lineup points
over the bench, money never spent) and the week-to-week drift of Sleeper's
projections that bid_value.DRIFT uses.
"""
from __future__ import annotations

import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import actuals  # noqa: E402
import bid_value as bv  # noqa: E402
from sources import Fetcher, nflverse_team  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LEAGUE_ID = json.loads((ROOT / "config.json").read_text())["league_id"]
PAST = 30 * 86400
SIMS = 100


def league_history(f: Fetcher, current: int) -> dict:
    out, lid = {}, LEAGUE_ID
    while lid and lid != "0":
        info = f.sleeper_cached(f"/league/{lid}", PAST)
        season = int(info["season"])
        age = PAST if season < current else 3600
        tx = {w: f.sleeper_cached(f"/league/{lid}/transactions/{w}", age) for w in range(1, 19)}
        mus = {}
        for w in range(1, 18):
            try:
                m = f.sleeper_cached(f"/league/{lid}/matchups/{w}", age)
            except Exception:  # noqa: BLE001
                m = []
            if m and any(x.get("points") for x in m):
                mus[w] = m
        out[season] = {"league": info, "tx": tx, "matchups": mus}
        lid = info.get("previous_league_id")
    return out


def projections(f: Fetcher, season: int, week: int, scoring: dict) -> dict[str, tuple[float, str | None]]:
    out = {}
    for pos in ("QB", "RB", "WR", "TE", "K", "DEF"):
        path = f"/projections/nfl/{season}/{week}?season_type=regular&position%5B%5D={pos}"
        for r in f.sleeper_root_cached(path, PAST):
            if r.get("player_id"):
                out[r["player_id"]] = (actuals.score(r.get("stats") or {}, scoring), nflverse_team(r.get("team")))
    return out


def replacement_levels(pj: dict, matchups: list[dict], sps: dict, rank: int = 4) -> dict:
    """The rank-th best unrostered projection at each position that week."""
    owned = {q for m in matchups for q in (m.get("players") or [])}
    by = {}
    for q, (pts, _) in pj.items():
        pos = pos_of(q, sps)
        if q not in owned and pos in ("QB", "RB", "WR", "TE", "K", "DEF"):
            by.setdefault(pos, []).append(pts)
    return {pos: sorted(v, reverse=True)[min(rank, len(v)) - 1] for pos, v in by.items() if v}


def pos_of(pid: str, sps: dict) -> str | None:
    return (sps.get(pid) or {}).get("position") or ("DEF" if pid.isalpha() else None)


def evaluate(H: dict, f: Fetcher, sps: dict, schedule: list[dict]) -> dict:
    games = defaultdict(set)   # (season, week) -> teams playing
    for g in schedule:
        games[(int(g["season"]), int(g["week"]))].update({g["home_team"], g["away_team"]})
    market_rows, results, calib = [], [], []
    for season in sorted(H):
        d = H[season]
        lg = d["league"]
        scoring = lg["scoring_settings"]
        budget = float(lg["settings"].get("waiver_budget") or 250)
        teams = int(lg["settings"].get("num_teams") or 12)
        slots = [x for x in lg["roster_positions"] if x not in ("BN", "IR", "TAXI")]
        mus = d["matchups"]
        claims = [t for w in sorted(d["tx"], key=int) for t in d["tx"][w] if t["type"] == "waiver" and t.get("adds")]
        claims.sort(key=lambda t: (t.get("leg") or 0, t.get("status_updated") or 0))
        spent = defaultdict(float)
        proj_cache = {}
        for t in claims:
            if t["status"] != "complete":
                continue
            w = t.get("leg") or 0
            bid = (t.get("settings") or {}).get("waiver_bid") or 0
            rid = t["roster_ids"][0]
            avg_left = budget - sum(spent.values()) / teams
            my_left = budget - spent[rid]
            spent[rid] += bid
            for pid in t["adds"]:
                pos = pos_of(pid, sps)
                if pos not in ("QB", "RB", "WR", "TE", "K", "DEF") or w < 1 or w > 17:
                    continue
                for x in (w, w - 1):
                    if x >= 1 and x not in proj_cache:
                        proj_cache[x] = projections(f, season, x, scoring)
                pj = proj_cache[w]
                prev = proj_cache.get(w - 1, {})
                if (w, "repl") not in proj_cache:
                    proj_cache[(w, "repl")] = replacement_levels(pj, mus.get(w, []), sps)
                value = (pj.get(pid) or (0.0, None))[0]
                mk = bv.market_before(market_rows, season, w, pos, value, avg_left)
                market_rows.append({"season": season, "leg": w, "pos": pos, "value": value,
                                    "frac": bid / avg_left if avg_left > 0 else 0.0})
                m = next((x for x in mus.get(w, []) if x["roster_id"] == rid), None)
                if not m or pid not in (m.get("players") or []):
                    continue   # no lineup record for that week (or he was gone by kickoff)
                drops = list((t.get("drops") or {}).keys())
                roster_ids = [q for q in m["players"] if q != pid] + [q for q in drops if q not in m["players"]]

                def entry(q):
                    pts, team = pj.get(q) or (0.0, None)
                    team = team or nflverse_team((sps.get(q) or {}).get("team") or (q if q.isalpha() else None))
                    # Out this week: later weeks at half his projection the week before
                    # (back at some point; the board uses return timelines instead).
                    later = pts if pts >= 0.5 else 0.5 * (prev.get(q) or (0.0, None))[0]
                    weekly = {}
                    for x in range(w, 18):
                        if team and team not in games[(season, x)]:
                            weekly[x] = None
                        else:
                            weekly[x] = pts if x == w else later
                    return {"id": q, "pos": pos_of(q, sps) or "?", "weekly": weekly}
                roster = [entry(q) for q in roster_ids]
                cand = entry(pid)
                imp = bv.importance(roster, cand, drops[0] if drops else None, slots, w, my_left,
                                    {"likely": mk["likely"], "p25": mk["p25"], "p75": mk["p75"], "p90": mk["p90"]},
                                    playoff_prob=0.5, sims=SIMS, replacement=proj_cache[(w, "repl")])
                others = [(o.get("settings") or {}).get("waiver_bid") or 0 for o in claims
                          if o is not t and o.get("leg") == w and pid in (o.get("adds") or {})
                          and o["status"] == "failed" and o["roster_ids"][0] != rid]
                # outcomes for the claimer
                starts, par, on = [], 0.0, 0
                for x in range(w, 18):
                    mx = next((y for y in mus.get(x, []) if y["roster_id"] == rid), None)
                    if not mx or pid not in (mx.get("players") or []):
                        break
                    on += 1
                    if pid in (mx.get("starters") or []):
                        starts.append(x)
                        i = mx["starters"].index(pid)
                        el = bv.SLOT_ELIGIBLE.get(slots[i] if i < len(slots) else "FLEX", set())
                        bench = [mx["players_points"].get(q, 0) for q in mx["players"]
                                 if q not in mx["starters"] and pos_of(q, sps) in el]
                        par += mx["players_points"].get(pid, 0) - (max(bench) if bench else 0)
                    if x > w:
                        p = next((y["p_start"] for y in imp["weeks"] if y["week"] == x), None)
                        if p is not None and x <= w + 4:
                            calib.append((p, pid in (mx.get("starters") or [])))
                old = (math.ceil(mk["likely"] * 1.1 + 0.5) if mk["likely"] >= 1 else 1)
                old = min(old, int(my_left))
                results.append({
                    "season": season, "leg": w, "pos": pos, "bid": bid, "others": max(others) if others else None,
                    "contested": bool(others), "class": imp["class"], "need": imp["need"],
                    "value": imp["value_dollars"], "new": imp["suggested"], "old": old,
                    "pts_over_lineup": imp["pts_over_lineup"],
                    "likely": mk["likely"], "started_now": w in starts, "starts_4": sum(1 for x in starts if x < w + 4),
                    "starts": len(starts), "par": round(par, 1), "weeks_on": on, "my_left": my_left})
    return {"results": results, "calib": calib}


def wins(bid: int | None, others: float | None) -> bool:
    return bid is not None and bid >= 0 and (others is None or bid > others)


def summarise(res: list[dict], calib: list) -> dict:
    out = {}
    useful = lambda r: r["starts_4"] >= 2  # noqa: E731  started at least twice in his first four weeks
    for lab, rs in (("all", res), ("useful (2+ starts in 4 weeks)", [r for r in res if useful(r)]),
                    ("never started", [r for r in res if r["starts"] == 0]),
                    ("contested", [r for r in res if r["contested"]])):
        if not rs:
            continue
        out[lab] = {
            "n": len(rs),
            "actual_spend": sum(r["bid"] for r in rs),
            "new_spend": sum(r["new"] for r in rs if wins(r["new"], r["others"]) and r["new"] >= 1)
            + 0,
            "old_spend": sum(r["old"] for r in rs if wins(r["old"], r["others"])),
            "new_win_rate": round(sum(wins(r["new"], r["others"]) and (r["new"] >= 1 or r["others"] is None)
                                      for r in rs) / len(rs), 3),
            "old_win_rate": round(sum(wins(r["old"], r["others"]) for r in rs) / len(rs), 3),
            "starts": sum(r["starts"] for r in rs),
        }
    by_cls = {}
    for c in bv.CLASSES:
        rs = [r for r in res if r["class"] == c]
        if rs:
            by_cls[c] = {"n": len(rs), "started_claim_week": round(sum(r["started_now"] for r in rs) / len(rs), 3),
                         "starts_in_4_weeks": round(statistics.mean(r["starts_4"] for r in rs), 2),
                         "never_started": round(sum(r["starts"] == 0 for r in rs) / len(rs), 3),
                         "actual_spend": sum(r["bid"] for r in rs), "new_spend": sum(r["new"] for r in rs),
                         "mean_value": round(statistics.mean(r["value"] for r in rs), 1)}
    bins = []
    for lo, hi in ((0, .1), (.1, .3), (.3, .5), (.5, .7), (.7, .9), (.9, 1.01)):
        xs = [s for p, s in calib if lo <= p < hi]
        ps = [p for p, s in calib if lo <= p < hi]
        if xs:
            bins.append({"p": f"{lo:.1f}-{min(hi, 1):.1f}", "n": len(xs), "predicted": round(statistics.mean(ps), 2),
                         "actual": round(sum(xs) / len(xs), 2)})
    by_season = {}
    for s in sorted({r["season"] for r in res}):
        rs = [r for r in res if r["season"] == s]
        u = [r for r in rs if useful(r)]
        nv = [r for r in rs if r["starts"] == 0]
        by_season[s] = {"n": len(rs), "useful_won_new": round(sum(wins(r["new"], r["others"]) for r in u) / max(len(u), 1), 3),
                        "useful_won_old": round(sum(wins(r["old"], r["others"]) for r in u) / max(len(u), 1), 3),
                        "never_started_spend_actual": sum(r["bid"] for r in nv),
                        "never_started_spend_new": sum(r["new"] for r in nv)}
    return {"groups": out, "by_class": by_cls, "p_start_calibration": bins, "by_season": by_season}


def baseline(H: dict, sps: dict) -> dict:
    """What FAAB bought in this league, per season."""
    out = {}
    for season in sorted(H):
        d = H[season]
        lg = d["league"]
        slots = [x for x in lg["roster_positions"] if x not in ("BN", "IR", "TAXI")]
        budget = float(lg["settings"].get("waiver_budget") or 250)
        teams = int(lg["settings"].get("num_teams") or 12)
        done = [t for w in d["tx"] for t in d["tx"][w] if t["type"] == "waiver" and t["status"] == "complete"]
        legs = defaultdict(float)
        rows = []
        for t in done:
            b = (t.get("settings") or {}).get("waiver_bid") or 0
            legs[t.get("leg")] += b
            rid = t["roster_ids"][0]
            for pid in (t.get("adds") or {}):
                st, par = 0, 0.0
                for x in range(t.get("leg") or 1, 18):
                    m = next((y for y in d["matchups"].get(x, []) if y["roster_id"] == rid), None)
                    if not m or pid not in (m.get("players") or []):
                        break
                    if pid in (m.get("starters") or []):
                        st += 1
                        i = m["starters"].index(pid)
                        el = bv.SLOT_ELIGIBLE.get(slots[i] if i < len(slots) else "FLEX", set())
                        bench = [m["players_points"].get(q, 0) for q in m["players"]
                                 if q not in m["starters"] and pos_of(q, sps) in el]
                        par += m["players_points"].get(pid, 0) - (max(bench) if bench else 0)
                rows.append((b, st, par))
        paid = [r for r in rows if r[0] > 0]
        spend = sum(r[0] for r in rows)
        starts = sum(r[1] for r in paid)
        par = sum(r[2] for r in paid)
        weeks_with_claims = sorted(w for w in legs if w)
        out[season] = {
            "claims_won": len(rows), "paid_claims": len(paid), "spend": round(spend), "budget_total": budget * teams,
            "share_spent": round(spend / (budget * teams), 3), "waiver_weeks": len(weeks_with_claims),
            "last_week": max(weeks_with_claims) if weeks_with_claims else None,
            "spend_by_week": {w: round(legs[w]) for w in weeks_with_claims},
            "paid_starts": starts, "dollars_per_start": round(spend / starts, 2) if starts else None,
            "pts_over_bench_per_start": round(par / starts, 2) if starts else None,
            "dollars_per_point": round(spend / par, 2) if par > 0 else None,
            "paid_never_started": sum(1 for r in paid if r[1] == 0),
            "spend_on_never_started": round(sum(r[0] for r in paid if r[1] == 0)),
        }
    return out


def main() -> None:
    f = Fetcher()
    current = int(f.sleeper_cached(f"/league/{LEAGUE_ID}", 3600)["season"])
    H = league_history(f, current)
    sps = f.sleeper_players()
    ev = evaluate(H, f, sps, f.schedule_all())
    out = {"baseline": baseline(H, sps), "backtest": summarise(ev["results"], ev["calib"]),
           "claims": ev["results"], "drift": bv.DRIFT, "pts_per_start": bv.PTS_PER_START, "sims": SIMS}
    path = ROOT / "reports" / "bid_value.json"
    path.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("baseline", "backtest")}, indent=1))


if __name__ == "__main__":
    main()
