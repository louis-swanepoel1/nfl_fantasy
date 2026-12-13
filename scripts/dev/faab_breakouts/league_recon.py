"""Step 2: what we knew before each of this league's waiver claims (2023-26), point in time.

    python3 scripts/dev/faab_breakouts/league_recon.py     # -> out/recon.json  (after league_tx.py, panel.py)

Rosters are replayed from each season's draft through every completed transaction, so the free-agent pool
just before a run is the league's real one. A claim's panel row is the first week whose game (his team's)
kicks off after the run: everything in the row is known before the run except the week's injury report.
For every RB/WR/TE claim: our value that week (own model, rolling origin) and his rank on it among the real
free agents at his position; the gamble signs (spikes.triggers); Sleeper's projection; the bid the
lineup-impact rule gave the claimer (reports/bid_value.json, joined on season/leg/pos/bid).
Also checks panel.py's dated free-agent proxy against the real rosters.
"""
from __future__ import annotations
import csv, gzip, json, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from sources import Fetcher, kickoff_utc, nflverse_team  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
CACHE = ROOT / ".cache"
PAST = 400 * 86400
SKILL = ("RB", "WR", "TE")


def load_panel():
    P = json.loads(gzip.decompress((OUT / "panel.json.gz").read_bytes()))
    return P, {(x["s"], x["w"], x["sid"]): x for x in P}


def kickoffs():
    ko = {}
    with (CACHE / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            if g["game_type"] == "REG" and int(g["season"]) >= 2021:
                t = kickoff_utc(g).timestamp() * 1000
                for tm in (g["home_team"], g["away_team"]):
                    ko[(int(g["season"]), int(g["week"]), tm)] = t
    return ko


def league_seasons(f):
    out, lid = {}, json.loads((ROOT / "config.json").read_text())["league_id"]
    while lid and lid != "0":
        info = f.sleeper_cached(f"/league/{lid}", PAST)
        season = int(info["season"])
        tx = []
        for w in range(1, 19):
            tx += f.sleeper_cached(f"/league/{lid}/transactions/{w}", PAST)
        picks = []
        for d in f.sleeper_cached(f"/league/{lid}/drafts", PAST):
            picks += f.sleeper_cached(f"/draft/{d['draft_id']}/picks", PAST)
        out[season] = {"tx": tx, "picks": picks}
        lid = info.get("previous_league_id")
    return out


class Rosters:
    """Who is rostered at any time: the draft, then completed transactions in order."""
    def __init__(self, d):
        self.start = {p["player_id"] for p in d["picks"]}
        self.ev = []
        for t in d["tx"]:
            if t.get("status") != "complete":
                continue
            self.ev.append((t.get("status_updated") or 0, list((t.get("adds") or {}).keys()), list((t.get("drops") or {}).keys())))
        self.ev.sort(key=lambda e: e[0])

    def at(self, ts):
        own = set(self.start)
        for t, adds, drops in self.ev:
            if t >= ts:
                break
            own -= set(drops)
            own |= set(adds)
        return own


def row_week(ko, key, season, sid, ts):
    """The first week (2..17) with a panel row for him whose game kicks off after ts."""
    for w in range(2, 18):
        r = key.get((season, w, sid))
        if r and ko.get((season, w, r["team"]), 0) > ts:
            return w
    return None


def week_at(ko, season, ts):
    """The first week any game of which kicks off after ts."""
    firsts = defaultdict(lambda: 9e18)
    for (s, w, _), t in ko.items():
        if s == season:
            firsts[w] = min(firsts[w], t)
    lasts = defaultdict(float)
    for (s, w, _), t in ko.items():
        if s == season:
            lasts[w] = max(lasts[w], t)
    return next((w for w in sorted(lasts) if lasts[w] > ts), None)


def main():
    f = Fetcher(CACHE)
    P, key = load_panel()
    ko = kickoffs()
    L = league_seasons(f)
    claims = json.loads((OUT / "claims.json").read_text())
    bv = defaultdict(list)
    for c in json.loads((ROOT / "reports/bid_value.json").read_text())["claims"]:
        bv[(c["season"], c["leg"], c["pos"], c["bid"])].append(c)
    by_sw = defaultdict(list)
    for x in P:
        by_sw[(x["s"], x["w"])].append(x)
    ros = {s: Rosters(d) for s, d in L.items()}
    out = []
    for c in claims:
        if not c["won"] or c["pos"] not in SKILL:
            continue
        s, ts = c["season"], c["ts"]
        w = row_week(ko, key, s, c["pid"], ts)
        wk_now = week_at(ko, s, ts)
        rec = dict(c, run_week=wk_now, row_week=w)
        b = bv.get((s, c["leg"], c["pos"], c["bid"]))
        if b and len(b) == 1:
            rec.update(bv_class=b[0]["class"], bv_new=b[0]["new"], bv_value=b[0]["value"], bv_starts4=b[0]["starts_4"], bv_starts=b[0]["starts"], bv_par=b[0]["par"])
        if w is not None and wk_now is not None and w <= wk_now + 1:
            r = key[(s, w, c["pid"])]
            owned = ros[s].at(ts - 1000)
            pool = [x for x in by_sw[(s, w)] if x["pos"] == c["pos"] and x["sid"] not in owned and ko.get((s, w, x["team"]), 0) > ts]
            pool_all = [x for x in by_sw[(s, w)] if x["sid"] not in owned and ko.get((s, w, x["team"]), 0) > ts]
            rank = 1 + sum(1 for x in pool if (x["val"] or 0) > (r["val"] or 0))
            rank_sl = 1 + sum(1 for x in pool if (x["sleeper"] or 0) > (r["sleeper"] or 0))
            rank_own = 1 + sum(1 for x in pool if (x["own"] or 0) > (r["own"] or 0))
            # over the 4th-best free agent at each position (bid_value's replacement level)
            repl = {}
            for p in SKILL:
                v = sorted((x["val"] or 0 for x in pool_all if x["pos"] == p), reverse=True)
                repl[p] = v[3] if len(v) > 3 else 0.0
            over = (r["val"] or 0) - repl[c["pos"]]
            rank_all = 1 + sum(1 for x in pool_all if (x["val"] or 0) - repl[x["pos"]] > over)
            rec.update({k: r[k] for k in ("own", "val", "sleeper", "recent", "trig", "mate", "mate_share", "lg_pts", "lg_snap", "lg_csh",
                                          "lg_tsh", "lg_opp", "lg_cut", "pre_snap", "pre_csh", "pre_tsh", "pre_pts", "n_games", "rank_ros", "rank_wk", "prev_ros", "rank_pre",
                                          "fa", "rookie", "pick", "yrs", "depth_rank", "esh", "status", "p_play", "n4_start", "n4_role", "n4_par", "ros_start", "ros_role",
                                          "ros_games", "ros_par", "team", "lg_role", "pre_role_n", "pre_n")})
            rec.update({k: r.get(k) for k in ("fa_rank", "tm_rank", "tm_fa_rank")})
            rec.update(pos_rank=rank, pos_rank_sleeper=rank_sl, pos_rank_own=rank_own, all_rank=rank_all, pool=len(pool), repl=round(repl[c["pos"]], 2))
        out.append(rec)
    (OUT / "recon.json").write_text(json.dumps(out))
    print(len(out), "RB/WR/TE winning claims;", sum(1 for x in out if "own" in x), "with a panel row")
    # --- the free-agent proxy against the real rosters, Tuesday before each week's first run
    real_fa_rows = []
    tab = defaultdict(lambda: [0, 0, 0, 0])   # season -> [proxy fa & real fa, proxy fa & rostered, proxy rostered & real fa, both rostered]
    for (s, w), rs in sorted(by_sw.items()):
        if s not in ros:
            continue
        first = min(t for (ss, ww, _), t in ko.items() if ss == s and ww == w)
        owned = ros[s].at(first - 2 * 86400 * 1000)
        for x in rs:
            real_fa = x["sid"] not in owned
            if real_fa:
                real_fa_rows.append([s, w, x["sid"]])
            tab[s][(0 if real_fa else 1) if x["fa"] else (2 if real_fa else 3)] += 1
    print("free-agent proxy vs real rosters (rows): season, proxy FA & real FA, proxy FA & rostered, proxy rostered & real FA, both rostered")
    for s, v in sorted(tab.items()):
        print(s, v, "proxy-FA precision", round(v[0] / (v[0] + v[1]), 3), "real-FA recall", round(v[0] / (v[0] + v[2]), 3))
    (OUT / "real_fa.json").write_text(json.dumps(real_fa_rows))
    (OUT / "fa_proxy.json").write_text(json.dumps({str(k): v for k, v in tab.items()}))


if __name__ == "__main__":
    main()
