"""Rival demand on waiver claims (research only; nothing here is wired).

Owner, 17 Dec 2026 (option card): "Start now (Recommended)" for the rival-demand research: how many
teams chase the same player, from this league's claims, so bids account for it.

    python3 scripts/research_rival_demand.py [--cache DIR] [--tx15 FILE] [--boards DIR]

Offline: reads only the Sleeper files already in the cache (league, transactions, matchups, weekly
projections and stats), never the network, and writes reports/registry/rival_demand_20261217.json
(+ the pre-registered rule in rival_demand_20261217.jsonl).

Method (point-in-time):
  - a RUN is one day's waiver processing (season, leg, UTC date of status_updated);
  - a CLAIM ROW is (run, player): every roster that bid on him in that run (winning and failed
    claims; a roster's highest bid), the winner and what he paid;
  - rosters before the run: the week's matchup rosters with every completed transaction of that
    leg at or after the run undone;
  - values: Sleeper's weekly projection on the league's scoring (the bid backtest's basis,
    scripts/bid_value_eval.py: a benchmark input for research; a live rule would count the boards'
    own plans instead, which only exist for the current week);
  - demand count `n_help`: teams whose best lineup this week rises 0.5+ with him (the waiver rule's
    bar), counted before the run. `rank`: his place among free agents at his position;
  - our bid: bid_value.importance from each bidder's seat (market strictly before the claim);
    a K or DEF is capped at 40% of FAAB (the switch's rule). Go for it is not replayed.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import actuals  # noqa: E402
import bid_value as bv  # noqa: E402
import lineup as LU  # noqa: E402
from sources import nflverse_team  # noqa: E402

POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
HELP_MIN = 0.5            # waivers.plays_for_me's bar: a week counts at 0.5+ points over my lineup
TOP_K = 5                 # candidates in a week's biggest run: the top free agents at each position (+ anyone claimed)
SIMS = 60
KDEF_CAP = 0.40           # the K/DEF switch's cap (share of FAAB)
# Pre-registered demand rule (primary): see REGISTERED below.
DEMAND_N = 3
DEMAND_Q = 0.75
MIN_POOL = 8
REGISTERED = {
    "id": "rival_demand_primary", "date": "2026-12-17",
    "rule": "when n_help >= 3 teams gain 0.5+ from him this week, the bid rises to the 75th percentile of "
            "this league's past contested winning bids at his position (share of average FAAB left, "
            "strictly before the run; under 8 such claims: all positions), never above his worth in whole "
            "dollars, my FAAB, or 40% of FAAB for K/DEF; never lowered",
    "metric": "share of bidder seats where the bid beats every rival's actual bid; FAAB spent on wins",
    "variants": ["n_help>=2", "n_help>=4", "rank==1 instead of n_help", "q=0.90",
                 "need75 (exploratory, added after the primary was scored): no demand count, the bid that beat "
                 "3 in 4 past runner-ups at his position in this kind of run"],
}


# ---------------------------------------------------------------------------
# Cache readers (no network)
# ---------------------------------------------------------------------------
class Cache:
    def __init__(self, d: Path):
        self.d = d

    def _read(self, name: str):
        p = self.d / name
        if not p.exists():
            return None
        x = json.loads(p.read_text())
        return x.get("data", x) if isinstance(x, dict) and "data" in x and len(x) <= 3 else x

    def v1(self, path: str):
        return self._read("sleeper_" + re.sub(r"[^A-Za-z0-9]", "_", path.strip("/")) + ".json")

    def root(self, path: str):
        return self._read("sleeper_root_" + re.sub(r"[^A-Za-z0-9]", "_", path.strip("/")) + ".json")


def pos_of(pid: str, sps: dict) -> str | None:
    return (sps.get(pid) or {}).get("position") or ("DEF" if pid.isalpha() else None)


def history(c: Cache, league_id: str, tx15: Path | None = None) -> dict:
    out, lid = {}, league_id
    while lid and lid != "0":
        info = c.v1(f"/league/{lid}")
        if not info:
            break
        season = int(info["season"])
        tx = {w: c.v1(f"/league/{lid}/transactions/{w}") or [] for w in range(1, 19)}
        if tx15 and lid == league_id and tx15.exists():
            tx[15] = json.loads(tx15.read_text())
        mus = {w: m for w in range(1, 18) if (m := c.v1(f"/league/{lid}/matchups/{w}"))}
        out[season] = {"league": info, "tx": tx, "matchups": mus}
        lid = info.get("previous_league_id")
    return out


def week_points(c: Cache, kind: str, season: int, week: int, scoring: dict) -> dict[str, tuple[float, str | None]]:
    out = {}
    if kind == "stats":
        rows = c.root(f"/stats/nfl/{season}/{week}?season_type=regular") or []
    else:
        rows = [r for pos in POSITIONS for r in
                (c.root(f"/projections/nfl/{season}/{week}?season_type=regular&position%5B%5D={pos}") or [])]
    for r in rows:
        if r.get("player_id"):
            out[r["player_id"]] = (actuals.score(r.get("stats") or {}, scoring), nflverse_team(r.get("team")))
    return out


# ---------------------------------------------------------------------------
# Claim rows
# ---------------------------------------------------------------------------
def run_key(t: dict) -> str:
    return datetime.fromtimestamp((t.get("status_updated") or 0) / 1000, timezone.utc).strftime("%Y-%m-%d")


def rosters_before(mus_w: list[dict], tx_w: list[dict], t0: int) -> dict[int, set]:
    """Each roster just before the run that starts at t0 (ms): the week's final rosters with every
    completed transaction of the leg at or after t0 undone, latest first."""
    ro = {m["roster_id"]: set(m.get("players") or []) for m in mus_w}
    later = sorted((t for t in tx_w if t.get("status") == "complete" and (t.get("status_updated") or 0) >= t0),
                   key=lambda t: -(t.get("status_updated") or 0))
    for t in later:
        for pid, rid in (t.get("adds") or {}).items():
            ro.setdefault(rid, set()).discard(pid)
        for pid, rid in (t.get("drops") or {}).items():
            ro.setdefault(rid, set()).add(pid)
    return ro


def lineup_total(ids, slots, pts, sps) -> float:
    return bv.best_lineup([{"id": q, "pos": pos_of(q, sps) or "?"} for q in ids], slots, pts)[0]


def build(H: dict, c: Cache, sps: dict, games: dict, with_bids: bool = True) -> dict:
    """(claim rows, candidate rows of each week's biggest run, bidder seats)."""
    claim_rows, cand_rows, seats = [], [], []
    market_rows, contested_hist = [], []          # winners so far, for the point-in-time prices
    need_hist = []                                # what each past winner needed (0 when nobody else bid)
    for season in sorted(H):
        d = H[season]
        lg = d["league"]
        scoring = lg["scoring_settings"]
        budget = float(lg["settings"].get("waiver_budget") or 250)
        teams = int(lg["settings"].get("num_teams") or 12)
        pstart = int(lg["settings"].get("playoff_week_start") or 15)
        slots = LU.starting_slots(lg["roster_positions"])
        spent = defaultdict(float)
        unc_season = defaultdict(list)            # this season's uncontested winning bids by position
        cont_max = {}                             # this season's highest contested winning bid by position
        for w in range(1, 18):
            tx_w = d["tx"].get(w) or []
            mus_w = d["matchups"].get(w)
            waiv = [t for t in tx_w if t.get("type") == "waiver" and t.get("adds")]
            if not waiv or not mus_w:
                for t in sorted(tx_w, key=lambda t: t.get("status_updated") or 0):
                    _spend(t, spent)
                continue
            pj = week_points(c, "proj", season, w, scoring)
            prev = week_points(c, "proj", season, w - 1, scoring) if w > 1 else {}
            act = week_points(c, "stats", season, w, scoring)
            pts = {q: v[0] for q, v in pj.items()}
            runs = defaultdict(list)
            for t in waiv:
                runs[run_key(t)].append(t)
            other = sorted((t for t in tx_w if not (t.get("type") == "waiver" and t.get("adds"))),
                           key=lambda t: t.get("status_updated") or 0)
            main_rk = max(sorted(runs), key=lambda k: len(runs[k]))    # the week's biggest run (ties: the earliest)
            for rk in sorted(runs):
                ts = runs[rk]
                ri = 0 if rk == main_rk else 1
                t0 = min(t.get("status_updated") or 0 for t in ts) - 1000
                while other and (other[0].get("status_updated") or 0) < t0:
                    _spend(other.pop(0), spent)
                ro = rosters_before(mus_w, tx_w, t0)
                owned = set().union(*ro.values()) if ro else set()
                avg_left = budget - sum(spent.values()) / teams
                left = {rid: budget - spent[rid] for rid in ro}
                base = {rid: lineup_total(ids, slots, pts, sps) for rid, ids in ro.items()}
                fa = defaultdict(list)
                for q, v in pts.items():
                    p = pos_of(q, sps)
                    if q not in owned and p in POSITIONS and v > 0:
                        fa[p].append((v, q))
                rank = {}
                for p in fa:
                    fa[p].sort(reverse=True)
                    rank.update({q: i + 1 for i, (_, q) in enumerate(fa[p])})
                bids = defaultdict(dict)             # pid -> {rid: (bid, won, note)}
                for t in ts:
                    b = (t.get("settings") or {}).get("waiver_bid") or 0
                    rid = t["roster_ids"][0]
                    for pid in t["adds"]:
                        cur = bids[pid].get(rid)
                        won = t.get("status") == "complete"
                        if cur is None or won or (b > cur[0] and not cur[1]):
                            bids[pid][rid] = (b, won, t)
                cands = set(bids) | ({q for p in fa for _, q in fa[p][:TOP_K]} if ri == 0 else set())
                gains = {}
                for pid in cands:
                    g = {rid: lineup_total(ids | {pid}, slots, pts, sps) - base[rid] for rid, ids in ro.items()}
                    gains[pid] = g
                claimed_run = set(bids)
                for pid in sorted(cands):
                    p = pos_of(pid, sps)
                    if p not in POSITIONS:
                        continue
                    g = gains[pid]
                    bd = bids.get(pid) or {}
                    winner = next((rid for rid, x in bd.items() if x[1]), None)
                    row = {"season": season, "week": w, "run": rk, "main_run": ri == 0, "pid": pid, "pos": p,
                           "playoff": w >= pstart, "proj": round(pts.get(pid, 0.0), 2), "rank": rank.get(pid),
                           "n_help": sum(1 for x in g.values() if x >= HELP_MIN),
                           "n_help15": sum(1 for x in g.values() if x >= 1.5),
                           "n_bidders": len(bd), "claimed": bool(bd)}
                    if ri == 0:
                        cand_rows.append(row)
                    if not bd:
                        continue
                    others_of = lambda rid: [x[0] for r2, x in bd.items() if r2 != rid]  # noqa: E731
                    unc = unc_season[p]
                    cont = [r for r in contested_hist if r["pos"] == p]
                    pool = cont if len(cont) >= MIN_POOL else contested_hist
                    price = {q: (bv.wquant([(r["frac"], 1.0) for r in pool], q) * avg_left if pool else None)
                             for q in (0.5, 0.75, 0.9)}
                    # exploratory (added after the primary was scored): the bid that beat 3 in 4 past
                    # runner-ups at his position in this kind of run, no demand count at all
                    np_ = [r for r in need_hist if r["pos"] == p and r["main"] == row["main_run"]]
                    np_ = np_ if len(np_) >= MIN_POOL else [r for r in need_hist if r["pos"] == p]
                    price["need75"] = (bv.wquant([(r["frac"], 1.0) for r in np_], 0.75) * avg_left
                                       if len(np_) >= MIN_POOL else None)
                    row.update({
                        "winner": winner, "paid": bd[winner][0] if winner is not None else None,
                        "second": max(others_of(winner)) if winner is not None and len(bd) > 1 else None,
                        "lost_other_reason": sum(1 for x in bd.values() if not x[1] and
                                                 "another owner" not in ((x[2].get("metadata") or {}).get("notes") or "")),
                        "uncontested_median": statistics.median(unc) if unc else None,
                        "contested_p75": price[0.75], "avg_left": round(avg_left, 1)})
                    claim_rows.append(row)
                    value = pts.get(pid, 0.0)
                    mk = bv.market_before(market_rows, season, w, p, value, avg_left)
                    row["market_likely"] = mk["likely"]
                    if with_bids and winner is not None:
                        # the fallback: the best free agent at his position nobody claimed in this run
                        fb = next((q for _, q in fa[p] if q != pid and q not in claimed_run), None)
                        repl = {pp: (fa[pp][min(4, len(fa[pp])) - 1][0] if fa[pp] else 0.0) for pp in POSITIONS}
                        for rid, (b, won, t) in bd.items():
                            seats.append(_seat(row, rid, b, won, t, ro, pts, prev, sps, games, slots, left, mk, repl,
                                               max(others_of(rid)) if len(bd) > 1 else None, price, fb, g, act,
                                               season, w, cont_max.get(p)))
                    if winner is not None:
                        frac = bd[winner][0] / avg_left if avg_left > 0 else 0.0
                        market_rows.append({"season": season, "leg": w, "pos": p, "value": value, "frac": frac})
                        sec = max(others_of(winner)) if len(bd) > 1 else None
                        need_hist.append({"pos": p, "main": row["main_run"],
                                          "frac": ((sec + 1) / avg_left if sec is not None and avg_left > 0 else 0.0)})
                        if len(bd) > 1:
                            contested_hist.append({"pos": p, "frac": frac})
                            cont_max[p] = max(cont_max.get(p, 0), bd[winner][0])
                        else:
                            unc.append(bd[winner][0])
                for t in sorted(ts, key=lambda t: t.get("status_updated") or 0):
                    _spend(t, spent)
            for t in other:
                _spend(t, spent)
    return {"claims": claim_rows, "cands": cand_rows, "seats": seats}


def _spend(t: dict, spent: dict) -> None:
    if t.get("status") != "complete":
        return
    if t.get("type") == "waiver":
        spent[t["roster_ids"][0]] += (t.get("settings") or {}).get("waiver_bid") or 0
    for x in t.get("waiver_budget") or []:
        spent[x.get("sender")] += x.get("amount") or 0
        spent[x.get("receiver")] -= x.get("amount") or 0


def _seat(row, rid, bid, won, t, ro, pts, prev, sps, games, slots, left, mk, repl, top_rival, price, fb, g, act,
          season, w, old_max=None) -> dict:
    pid, p = row["pid"], row["pos"]
    drops = [q for q in (t.get("drops") or {})]
    ids = (ro.get(rid) or set()) - {pid}

    def entry(q):
        v = pts.get(q, 0.0)
        team = nflverse_team((sps.get(q) or {}).get("team") or (q if q.isalpha() else None))
        later = v if v >= 0.5 else 0.5 * (prev.get(q) or (0.0, None))[0]
        return {"id": q, "pos": pos_of(q, sps) or "?",
                "weekly": {x: (None if team and team not in games[(season, x)] else (v if x == w else later))
                           for x in range(w, 18)}}
    my_left = left.get(rid, 0.0)
    imp = bv.importance([entry(q) for q in sorted(ids)], entry(pid), drops[0] if drops and drops[0] in ids else None,
                        slots, w, my_left, {k: mk[k] for k in ("likely", "p25", "p75", "p90")},
                        playoff_prob=0.5, sims=SIMS, replacement=repl)
    cap = math.floor(max(0.0, my_left))
    if p in ("K", "DEF"):
        cap = min(cap, math.floor(KDEF_CAP * max(0.0, my_left)))
    worth = min(bv.dollars(imp["value_dollars"]), cap)
    ours = min(int(imp["suggested"] or 0), cap)

    def aware(n_ok: bool, q: float) -> int:
        pr = price.get(q)
        if not n_ok or pr is None or ours < 1:
            return ours
        return max(ours, min(worth, int(math.ceil(pr))))
    base_tot = lineup_total(ids, slots, pts, sps)
    gain = g.get(rid, 0.0) if pid not in (ro.get(rid) or set()) else lineup_total(ids | {pid}, slots, pts, sps) - base_tot
    gain_fb = (lineup_total(ids | {fb}, slots, pts, sps) - base_tot) if fb else 0.0
    return {"season": season, "week": w, "pid": pid, "pos": p, "rid": rid, "bid": bid, "won": won,
            "top_rival": top_rival, "contested": top_rival is not None, "n_help": row["n_help"],
            "rank": row["rank"], "playoff": row["playoff"], "class": imp["class"], "worth": worth,
            "ours": ours, "left": my_left, "main_run": row["main_run"],
            # the K/DEF rule before 17 Dec: a dollar over every contested claim at the position this season
            "beat_all": (max(ours, min(worth, int(old_max) + 1)) if old_max and ours >= 1 else ours),
            "aware": aware(row["n_help"] >= DEMAND_N, DEMAND_Q),
            "aware_n2": aware(row["n_help"] >= 2, DEMAND_Q), "aware_n4": aware(row["n_help"] >= 4, DEMAND_Q),
            "aware_rank1": aware(row["rank"] == 1, DEMAND_Q), "aware_q90": aware(row["n_help"] >= DEMAND_N, 0.9),
            "need75": aware(True, "need75"),
            "gain_proj": round(gain, 2), "gain_fb_proj": round(max(gain_fb, 0.0), 2),
            "act": act.get(pid, (None,))[0], "act_fb": act.get(fb, (None,))[0] if fb else None}


# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------
def rate(k: int, n: int) -> dict:
    p = k / n if n else None
    return {"k": k, "n": n, "p": round(p, 3) if n else None,
            "se": round(math.sqrt(p * (1 - p) / n), 3) if n else None}


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 1) if xs else None


def q1(claims: list[dict]) -> dict:
    won = [r for r in claims if r["winner"] is not None]

    def cell(rs):
        con = [r for r in rs if r["n_bidders"] >= 2]
        return {"rows": len(rs), "contested": rate(len(con), len(rs)),
                "three_plus": rate(sum(r["n_bidders"] >= 3 for r in rs), len(rs)),
                "paid_uncontested_med": med(r["paid"] for r in rs if r["n_bidders"] == 1),
                "paid_contested_med": med(r["paid"] for r in con),
                "second_med": med(r["second"] for r in con),
                "overpay_med": med(r["paid"] - r["second"] for r in con),
                "our_uncontested_med": med(r["uncontested_median"] for r in con),
                "market_likely_med": med(r["market_likely"] for r in con),
                "contested_above_uncontested_price": rate(
                    sum(r["second"] >= (r["uncontested_median"] or 0) for r in con if r["uncontested_median"] is not None),
                    sum(r["uncontested_median"] is not None for r in con)),
                "rival_at_or_over_market": rate(sum(r["second"] >= r["market_likely"] for r in con), len(con)),
                # what one more bidder had to bid to take him: a dollar over the winner
                "to_take_him": {str(q): round(bv.wquant([(r["paid"] + 1, 1.0) for r in rs], q), 1) if rs else None
                                for q in (0.5, 0.75, 0.9)},
                # what the winner needed: a dollar over the runner-up ($0 when nobody else bid)
                "winner_needed": {str(q): round(bv.wquant([((r["second"] + 1) if r["second"] is not None else 0, 1.0)
                                                           for r in rs], q), 1) if rs else None for q in (0.5, 0.75, 0.9)}}
    out = {"all": cell(won), "no_winner_rows": len(claims) - len(won),
           "no_winner_rows_with_a_lost_claim": sum(1 for r in claims if r["winner"] is None
                                                   and r["n_bidders"] > r["lost_other_reason"]),
           "failed_other_reason": sum(r["lost_other_reason"] for r in claims)}
    for p in POSITIONS:
        out[p] = cell([r for r in won if r["pos"] == p])
        out[p + "_main_run"] = cell([r for r in won if r["pos"] == p and r["main_run"]])
    out["top_fa"] = cell([r for r in won if r["rank"] == 1])
    out["rank_2_3"] = cell([r for r in won if r["rank"] in (2, 3)])
    out["rank_4_plus_or_unranked"] = cell([r for r in won if r["rank"] not in (1, 2, 3)])
    out["playoff_weeks"] = cell([r for r in won if r["playoff"]])
    out["regular_weeks"] = cell([r for r in won if not r["playoff"]])
    out["main_run"] = cell([r for r in won if r["main_run"]])
    out["other_runs"] = cell([r for r in won if not r["main_run"]])
    for s in sorted({r["season"] for r in won}):
        out[f"season_{s}"] = cell([r for r in won if r["season"] == s])
    return out


def q2(cands: list[dict], claims: list[dict]) -> dict:
    """Calibration of simple rules on each week's biggest run: the top free agents at each position
    plus anyone claimed. Fit on seasons before, scored on each season (walk-forward by season)."""
    def bucket(n):
        return "0" if n == 0 else "1" if n == 1 else "2" if n == 2 else "3-4" if n <= 4 else "5+"
    out = {"by_n_help": {}, "by_rank": {}, "by_pos_n_help": {}}
    for key, f in (("by_n_help", lambda r: bucket(r["n_help"])),
                   ("by_rank", lambda r: str(r["rank"]) if r["rank"] and r["rank"] <= 3 else "4+"),
                   ("by_pos_n_help", lambda r: ("KDEF" if r["pos"] in ("K", "DEF") else "QB" if r["pos"] == "QB" else "FLEX")
                    + " " + ("3+" if r["n_help"] >= 3 else "<3"))):
        cells = defaultdict(list)
        for r in cands:
            cells[f(r)].append(r)
        for k in sorted(cells):
            rs = cells[k]
            paid = [c["paid"] for c in claims if c["main_run"] and c["winner"] is not None
                    and f(c) == k]
            out[key][k] = {"rows": len(rs), "claimed": rate(sum(r["n_bidders"] >= 1 for r in rs), len(rs)),
                           "contested": rate(sum(r["n_bidders"] >= 2 for r in rs), len(rs)),
                           "contested_if_claimed": rate(sum(r["n_bidders"] >= 2 for r in rs),
                                                        sum(r["n_bidders"] >= 1 for r in rs)),
                           "paid_med": med(paid), "paid_p75": round(bv.wquant([(x, 1.0) for x in paid], 0.75), 1) if paid else None}
    # walk-forward: P(contested) from the n_help bucket x playoff cell of earlier seasons
    seasons = sorted({r["season"] for r in cands})
    pred = []
    for s in seasons[1:]:
        tr = [r for r in cands if r["season"] < s]
        base = sum(r["n_bidders"] >= 2 for r in tr) / len(tr)
        cell = defaultdict(list)
        for r in tr:
            cell[bucket(r["n_help"])].append(r["n_bidders"] >= 2)
        for r in cands:
            if r["season"] == s:
                xs = cell.get(bucket(r["n_help"])) or []
                p = (sum(xs) + 5 * base) / (len(xs) + 5)
                pred.append((s, p, base, r["n_bidders"] >= 2))
    cal = []
    for lo, hi in ((0, .03), (.03, .08), (.08, .15), (.15, 1.01)):
        xs = [x for x in pred if lo <= x[1] < hi]
        if xs:
            cal.append({"p": f"{lo:.2f}-{hi:.2f}", "n": len(xs), "predicted": round(statistics.mean(x[1] for x in xs), 3),
                        "actual": round(sum(x[3] for x in xs) / len(xs), 3)})
    brier = lambda i: round(statistics.mean((x[i] - x[3]) ** 2 for x in pred), 5)  # noqa: E731
    out["walk_forward"] = {"n": len(pred), "brier_rule": brier(1), "brier_base_rate": brier(2), "calibration": cal,
                           "by_season": {s: {"rule": round(statistics.mean((x[1] - x[3]) ** 2 for x in pred if x[0] == s), 5),
                                             "base": round(statistics.mean((x[2] - x[3]) ** 2 for x in pred if x[0] == s), 5)}
                                         for s in seasons[1:]}}
    return out


def wins(b: int, s: dict) -> bool:
    return b >= 1 and (s["top_rival"] is None or b > s["top_rival"])


def q3(seats: list[dict]) -> dict:
    def cell(rs):
        o = {"seats": len(rs)}
        for k in ("ours", "aware", "aware_n2", "aware_n4", "aware_rank1", "aware_q90", "need75"):
            o[k] = {"win": rate(sum(wins(s[k], s) for s in rs), len(rs)),
                    "spend_on_wins": sum(s[k] for s in rs if wins(s[k], s)),
                    "no_claim": sum(s[k] < 1 for s in rs),
                    "raised": sum(s[k] > s["ours"] for s in rs)}
        o["actual"] = {"win": rate(sum(s["won"] for s in rs), len(rs)), "spend_on_wins": sum(s["bid"] for s in rs if s["won"])}
        o["flipped_to_win"] = sum(wins(s["aware"], s) and not wins(s["ours"], s) for s in rs)
        o["extra_paid_where_ours_won_anyway"] = sum(s["aware"] - s["ours"] for s in rs if wins(s["ours"], s))
        o["lost_though_worth_enough"] = sum((not wins(s["ours"], s)) and s["worth"] > (s["top_rival"] or 0) and s["ours"] >= 1
                                            for s in rs)
        o["lost_worth_too_low"] = sum((not wins(s["ours"], s)) and s["worth"] <= (s["top_rival"] or 0) and s["ours"] >= 1
                                      for s in rs)
        return o
    out = {"all": cell(seats), "contested": cell([s for s in seats if s["contested"]]),
           "uncontested": cell([s for s in seats if not s["contested"]])}
    for p in POSITIONS:
        out[p] = {"contested": cell([s for s in seats if s["pos"] == p and s["contested"]]),
                  "uncontested": cell([s for s in seats if s["pos"] == p and not s["contested"]])}
    out["starter_now_contested"] = cell([s for s in seats if s["class"] == "starter now" and s["contested"]])
    out["by_season_contested"] = {s0: cell([s for s in seats if s["season"] == s0 and s["contested"]])
                                  for s0 in sorted({s["season"] for s in seats})}
    return out


def q4(seats: list[dict]) -> dict:
    out = {}
    for lab, pp in (("K", ("K",)), ("DEF", ("DEF",)), ("K+DEF", ("K", "DEF"))):
        rs = [s for s in seats if s["pos"] in pp and s["ours"] >= 1]
        con = [s for s in rs if s["contested"]]
        lost = [s for s in con if not wins(s["ours"], s)]
        cost = [max(0.0, s["gain_proj"] - s["gain_fb_proj"]) for s in lost]
        real = [s["act"] - s["act_fb"] for s in lost if s["act"] is not None and s["act_fb"] is not None]
        need = [s["top_rival"] + 1 for s in lost]
        can = [s for s in lost if s["worth"] > s["top_rival"]]
        ws = [s for s in rs if s["won"]]              # one seat a claim row: the winner's
        wl = [s for s in ws if not wins(s["ours"], s)]
        se = lambda xs: round(statistics.pstdev(xs) / math.sqrt(len(xs)), 2) if len(xs) > 1 else None  # noqa: E731
        pol = {k: {"win_if_contested": rate(sum(wins(s[k], s) for s in con), len(con)),
                   "spend_on_wins": sum(s[k] for s in rs if wins(s[k], s)),
                   "spend_on_uncontested": sum(s[k] for s in rs if not s["contested"])}
               for k in ("ours", "beat_all", "aware", "need75")}
        out[lab] = {"seats_we_would_claim": len(rs), "contested": rate(len(con), len(rs)),
                    "winner_seat": {"rows": len(ws), "lost": rate(len(wl), len(ws)),
                                    "lost_main_run": rate(sum(1 for s in wl if s["main_run"]),
                                                          sum(1 for s in ws if s["main_run"]))},
                    "policies": pol, "real_points_vs_fallback_se": se(real),
                    "proj_points_lost_se": se(cost),
                    "lost_if_contested": rate(len(lost), len(con)), "lost_of_all": rate(len(lost), len(rs)),
                    "proj_points_lost_mean": round(statistics.mean(cost), 2) if cost else None,
                    "proj_points_lost_total": round(sum(cost), 1),
                    "real_points_vs_fallback_mean": round(statistics.mean(real), 2) if real else None,
                    "real_n": len(real), "price_to_win_med": med(need),
                    "price_to_win_p75": round(bv.wquant([(x, 1.0) for x in need], 0.75), 1) if need else None,
                    "winnable_within_worth": rate(len(can), len(lost)),
                    "extra_faab_to_win_those": sum(s["top_rival"] + 1 - s["ours"] for s in can),
                    "weeks": len({(s["season"], s["week"]) for s in rs}),
                    "playoff_lost": rate(sum(not wins(s["ours"], s) for s in con if s["playoff"]),
                                         sum(1 for s in con if s["playoff"]))}
    return out


def live(boards_dir: Path, tx15: Path | None, sps: dict) -> dict | None:
    """Week 15 of 2026: how many of our 12 boards planned each claim, and what the league did."""
    if not boards_dir.exists() or not tx15 or not tx15.exists():
        return None
    want = defaultdict(list)
    for p in sorted(boards_dir.glob("*.json")):
        b = json.loads(p.read_text())
        for s in ((b.get("waivers") or {}).get("plan") or {}).get("steps") or []:
            if s.get("add"):
                want[s["add"]["id"]].append({"board": int(p.stem), "bid": s.get("bid"), "likely": s.get("likely"),
                                             "gain_week": s.get("gain_week")})
    tx = [t for t in json.loads(tx15.read_text()) if t.get("type") in ("waiver", "free_agent") and t.get("adds")]
    got = defaultdict(list)
    for t in tx:
        for pid in t["adds"]:
            got[pid].append({"run": run_key(t), "type": t["type"], "roster": t["roster_ids"][0], "status": t["status"],
                             "bid": (t.get("settings") or {}).get("waiver_bid")})
    rows = []
    for pid in sorted(set(want) | set(got), key=lambda q: -len(want.get(q, []))):
        rows.append({"pid": pid, "pos": pos_of(pid, sps), "boards": len(want.get(pid, [])),
                     "our_bids": [x["bid"] for x in want.get(pid, [])],
                     "rosters_that_claimed": sorted({x["roster"] for x in got.get(pid, [])}),
                     "claims": got.get(pid, []),
                     "claimed_by_a_board_that_planned_it": sorted({x["roster"] for x in got.get(pid, [])}
                                                                  & {x["board"] for x in want.get(pid, [])})})
    return {"rows": rows}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=str(ROOT / ".cache"))
    ap.add_argument("--tx15", default="")
    ap.add_argument("--boards", default="")
    ap.add_argument("--no-bids", action="store_true")
    a = ap.parse_args()
    c = Cache(Path(a.cache))
    reg = ROOT / "reports" / "registry"
    regf = reg / "rival_demand_20261217.jsonl"
    cfg = json.loads((ROOT / "config.json").read_text())
    sps = json.loads((Path(a.cache) / "sleeper_players.json").read_text())
    games = defaultdict(set)
    import csv
    with open(Path(a.cache) / "games.csv") as fh:
        for gm in csv.DictReader(fh):
            games[(int(gm["season"]), int(gm["week"]))].update({nflverse_team(gm["home_team"]), nflverse_team(gm["away_team"])})
    tx15 = Path(a.tx15) if a.tx15 else None
    H = history(c, cfg["league_id"], tx15)
    B = build(H, c, sps, games, with_bids=not a.no_bids)
    out = {"registered": REGISTERED, "seasons": sorted(H), "claim_rows": len(B["claims"]),
           "candidate_rows": len(B["cands"]), "seats": len(B["seats"]),
           "q1": q1(B["claims"]), "q2": q2(B["cands"], B["claims"]),
           "q3": q3(B["seats"]) if B["seats"] else None, "q4": q4(B["seats"]) if B["seats"] else None,
           "live_week15": live(Path(a.boards), tx15, sps) if a.boards else None}
    (reg / "rival_demand_20261217.json").write_text(json.dumps(out, indent=1))
    with regf.open("w") as fh:
        fh.write(json.dumps({"registered": REGISTERED}) + "\n")
        if B["seats"]:
            fh.write(json.dumps({"result": "primary", "contested": out["q3"]["contested"]["aware"],
                                 "baseline": out["q3"]["contested"]["ours"]}) + "\n")
            for v in ("aware_n2", "aware_n4", "aware_rank1", "aware_q90", "need75"):
                fh.write(json.dumps({"result": v, "contested": out["q3"]["contested"][v]}) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
