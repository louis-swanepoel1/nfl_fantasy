"""Step 1: this league's waiver claims 2023-26, with every competing bid.

    python3 scripts/dev/faab_breakouts/league_tx.py [--cache DIR]

Reads Sleeper (cached) for config.json's league and its predecessors, writes
OUT/claims.json: one row per (season, run, player) with the winning bid, the
losing bids, whether he was drafted that season, and who claimed him.
A "run" is one waiver run: claims on a player processed
within 2 hours of each other.
"""
from __future__ import annotations
import json, sys, statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from sources import Fetcher  # noqa: E402

CACHE = Path(sys.argv[sys.argv.index("--cache") + 1]) if "--cache" in sys.argv else Path("/home/user/nfl_fantasy/.cache")
OUT = ROOT / "scripts/dev/faab_breakouts/out"
PAST = 400 * 86400


def history(f):
    out, lid = {}, json.loads((ROOT / "config.json").read_text())["league_id"]
    while lid and lid != "0":
        info = f.sleeper_cached(f"/league/{lid}", PAST)
        season = int(info["season"])
        tx = []
        for w in range(1, 19):
            tx += f.sleeper_cached(f"/league/{lid}/transactions/{w}", PAST if season < 2026 else 6 * 3600)
        drafts = f.sleeper_cached(f"/league/{lid}/drafts", PAST)
        picks = []
        for d in drafts:
            picks += f.sleeper_cached(f"/draft/{d['draft_id']}/picks", PAST)
        out[season] = {"league": info, "tx": tx, "picks": picks}
        lid = info.get("previous_league_id")
    return out


def main():
    f = Fetcher(CACHE)
    sps = f.sleeper_players()
    H = history(f)
    rows = []
    for season in sorted(H):
        d = H[season]
        budget = float(d["league"]["settings"].get("waiver_budget") or 250)
        drafted = {p["player_id"]: p.get("round") for p in d["picks"]}
        byp = defaultdict(list)
        for t in d["tx"]:
            if t["type"] != "waiver" or not t.get("adds"):
                continue
            for pid in t["adds"]:
                byp[pid].append(t)      # by player and time: Sleeper's leg can lag the run (two legs, one run)
        spent = defaultdict(float)
        order = sorted(byp.items(), key=lambda kv: min(x.get("status_updated") or 0 for x in kv[1]))
        for pid, ts in order:
            # split into runs by processing time
            ts.sort(key=lambda t: t.get("status_updated") or 0)
            runs, cur = [], []
            for t in ts:
                if cur and (t["status_updated"] - cur[-1]["status_updated"]) > 2 * 3600 * 1000:
                    runs.append(cur); cur = []
                cur.append(t)
            runs.append(cur)
            for run in runs:
                win = [t for t in run if t["status"] == "complete"]
                bids = sorted(((t.get("settings") or {}).get("waiver_bid") or 0 for t in run), reverse=True)
                # one team may file several claims for the same player (different drops): count teams
                per_team = {}
                for t in run:
                    b = (t.get("settings") or {}).get("waiver_bid") or 0
                    per_team[t["roster_ids"][0]] = max(per_team.get(t["roster_ids"][0], 0), b)
                tb = sorted(per_team.values(), reverse=True)
                p = sps.get(pid) or {}
                w = win[0] if win else None
                wb = ((w.get("settings") or {}).get("waiver_bid") or 0) if w else None
                rid = w["roster_ids"][0] if w else None
                left = budget - spent[rid] if w else None
                if w:
                    spent[rid] += wb
                rows.append({
                    "season": season, "leg": (w or run[0]).get("leg") or 0, "pid": pid,
                    "name": p.get("full_name") or pid, "pos": p.get("position") or ("DEF" if pid.isalpha() else None),
                    "years_exp_now": p.get("years_exp"), "gsis": p.get("gsis_id"),
                    "won": bool(w), "bid": wb, "share": (wb / budget) if w else None,
                    "share_left": (wb / left) if w and left > 0 else None, "left_before": left,
                    "roster": rid, "ts": (w or run[0]).get("status_updated"),
                    "teams_bidding": len(tb), "team_bids": tb, "second": tb[1] if len(tb) > 1 else 0,
                    "drafted_round": drafted.get(pid), "budget": budget,
                    "drops": list(((w or {}).get("drops") or {}).keys()),
                })
    OUT.mkdir(exist_ok=True)
    (OUT / "claims.json").write_text(json.dumps(rows))
    for season in sorted(H):
        r = [x for x in rows if x["season"] == season and x["won"]]
        b = sorted(x["bid"] for x in r)
        q = lambda p: b[min(len(b) - 1, int(p * len(b)))]
        print(season, "won claims", len(r), "paid", sum(1 for x in b if x > 0), "median", q(.5), "p90", q(.9), "p95", q(.95), "p99", q(.99), "max", b[-1],
              "legs", sorted({x["leg"] for x in r})[:1], sorted({x["leg"] for x in r})[-1:], "budget", r[0]["budget"], "picks", len(H[season]["picks"]))


if __name__ == "__main__":
    main()
