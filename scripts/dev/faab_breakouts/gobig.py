"""The "Go big" tier: does anything dated separate a rare, massive-bid free agent from an ordinary
"Go for it" one?  (owner, 14 Dec 2026; research only, nothing wired)

    python3 scripts/dev/faab_breakouts/gobig.py        # -> out/gobig.json, prints the tables (numpy offline, ~30 s)
    (after panel.py, league_tx.py, league_recon.py)

Go for it flag   a free-agent (dated proxy) RB/WR/TE whose value this week on our model ranks as a 12-team
                 starter at his position (RB top 24, WR top 36, TE top 12), first time this season.
Go big outcome   from the flag week to Week 17 he played at least half of his team's games (3+) and his
                 points a game in the games he played rank RB top 12 / WR top 24 / TE top 8 among the
                 players at his position who also played half of those weeks.  Needs 3+ team games left.
Signals          fixed thresholds, set before looking at outcomes; all on the flag week's row (known before
                 that week's game; the waiver run is 1-4 days earlier, see the report's look-ahead note).
Tests            every signal against the flags it does not fire on (two proportions), by season; a small
                 rolling-origin logistic model as a ceiling check; this league's bids on the flags.
"""
from __future__ import annotations
import csv, json, math, statistics, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import own_model_eval as E  # noqa: E402

CACHE = ROOT / ".cache"
SEASONS = (2021, 2022, 2023, 2024, 2025, 2026)
LAST = 17
BIG_CUT = {"RB": 12, "WR": 24, "TE": 8}       # the Go big outcome: points a game, rest of season
HIGH = {"RB": 12, "WR": 24, "TE": 8}          # "high inside the starter cut" this week
MIN_LEFT = 3
BIG_PAR = 40.0          # second outcome: 40+ points over the startable cut, rest of season
SKILL = ("RB", "WR", "TE")
FA_RANK = {"RB": 45, "WR": 60, "TE": 16}      # panel.FA_RANK


def z2(k1, n1, k0, n0):
    if not n1 or not n0:
        return None
    p = (k1 + k0) / (n1 + n0)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n0))
    return round((k1 / n1 - k0 / n0) / se, 1) if se else None


def q(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(p * len(v)))] if v else None


def load_extra():
    """ep_weekly expected points, red-zone touches and team PROE by week, roster status and birth year."""
    xfp, rz, proe, ros, born = {}, {}, {}, {}, {}
    for s in SEASONS:
        fp = CACHE / f"ep_weekly_{s}.csv"
        if fp.exists():
            with fp.open(newline="") as fh:
                for r in csv.DictReader(fh):
                    try:
                        xfp[(s, int(r["week"]), r["player_id"])] = float(r["total_fantasy_points_exp"] or 0)
                    except ValueError:
                        pass
        fp = CACHE / f"pbp_agg_{s}.json"
        if fp.exists():
            d = json.loads(fp.read_text())
            for k, v in d["rz"].items():
                g, w = k.split("|")
                rz[(s, int(w), g)] = v
            for k, v in d["proe"].items():
                t, w = k.split("|")
                proe[(s, int(w), t)] = v
        fp = CACHE / f"roster_weekly_{s}.csv"
        if fp.exists():
            with fp.open(newline="") as fh:
                for r in csv.DictReader(fh):
                    if r.get("game_type", "REG") != "REG" or not r.get("gsis_id"):
                        continue
                    ros[(s, int(r["week"]), r["gsis_id"])] = (r.get("status"), r.get("status_description_abbr"))
                    if r.get("birth_date"):
                        born[r["gsis_id"]] = int(r["birth_date"][:4])
    return xfp, rz, proe, ros, born


def outcomes(hist, flags):
    """Go big outcome and its parts for each flag (in place)."""
    game_at = {g: dict(gs) for g, gs in hist.games.items()}
    last_played = {s: max((k[1] for gs in hist.games.values() for k, _ in gs if k[0] == s), default=0) for s in SEASONS}
    by_pos = defaultdict(list)          # (season, pos) -> [(gsis, {week: pts})]
    for g, gs in hist.games.items():
        per = defaultdict(dict)
        for (s, w), gm in gs:
            if gm["pos"] in SKILL and s in SEASONS and w <= LAST:
                per[(s, gm["pos"])][w] = gm["pts"]
        for k, d in per.items():
            by_pos[k].append((g, d))
    cache = {}
    for x in flags:
        s, w, pos, g = x["s"], x["w"], x["pos"], x["g"]
        tg = [k for k in hist.team_games.get((x["team"], s), []) if w <= k <= min(LAST, last_played[s])]
        x["left"] = len(tg)
        need = max(MIN_LEFT, (len(tg) + 1) // 2)
        key = (s, w, pos, need)
        if key not in cache:
            ppg = {}
            for pg, d in by_pos[(s, pos)]:
                v = [p for k, p in d.items() if w <= k]
                if len(v) >= need:
                    ppg[pg] = sum(v) / len(v)
            cache[key] = ppg
        ppg = cache[key]
        mine = [gm["pts"] for k, gm in game_at.get(g, {}).items() if k[0] == s and w <= k[1] <= LAST]
        x["ros_played"] = len(mine)
        x["ros_ppg"] = round(sum(mine) / len(mine), 2) if mine else None
        x["ros_rank"] = (1 + sum(1 for v in ppg.values() if v > ppg[g])) if g in ppg else None
        x["testable"] = len(tg) >= MIN_LEFT
        x["gobig"] = bool(x["ros_rank"] and x["ros_rank"] <= BIG_CUT[pos])
        x["lead"] = x["ros_games"] >= MIN_LEFT and x["ros_role"] >= 2 * x["ros_games"] / 3
        x["changer"] = x["ros_start"] >= max(3, (x["ros_games"] + 1) // 2)
        x["big40"] = x["ros_par"] >= BIG_PAR
        # the absent starter, after the fact: how many of the team's next 4 games he missed (a ceiling for "news")
        m = x.get("key_mate")
        if m:
            n4 = tg[:4]
            x["mate_missed4"] = sum(1 for k in n4 if (s, k) not in game_at.get(m["g"], {}))
            x["mate_n4"] = len(n4)
    return last_played


def signals(x) -> dict:
    """Every dated candidate, as fixed-threshold yes/no rules."""
    pos, rb = x["pos"], x["pos"] == "RB"
    m = x.get("key_mate")
    key = bool(m) and m["share"] >= C.KEY_SHARE[pos]
    out_sum = sum(a["share"] for a in x.get("mates") or [])
    pick = round(math.exp(x["pick"])) if x.get("pick") is not None else 260
    snap, opp = x.get("lg_snap") or 0.0, x.get("lg_opp") or 0.0
    d = {
        "RB": rb, "WR": pos == "WR", "TE": pos == "TE",
        "high in the cut (RB top 12 / WR top 24 / TE top 8 this week)": x["lr"] <= HIGH[pos],
        "top 6 RB / top 12 WR / top 4 TE this week": x["lr"] <= HIGH[pos] // 2,
        "starter out: a key teammate is out": key,
        "starter out, on a reserve list": key and m["long"],
        "starter out, not on a reserve list (short)": key and not m["long"],
        "starter out and newly out (0-1 games missed so far)": key and m.get("missed", 9) <= 1,
        "starter out who was a real starter (12+ points a game)": key and (m.get("ppg") or 0) >= 12,
        "big vacated share (RB 55%+ of carries / 30%+ of targets out)": out_sum >= (0.55 if rb else 0.30),
        "no teammate out (he took the job)": out_sum < 0.10,
        "single heir: our top back / receiver on his team": x.get("tm_rank") == 1,
        "depth chart: listed first": x.get("depth_rank") == 1,
        "lead share last game (RB 60%+ carries / 25%+ targets)": (x.get("lg_csh") or 0) >= 0.60 if rb else (x.get("lg_tsh") or 0) >= 0.25,
        "full-time snaps last game (RB 65%+ / WR,TE 85%+)": snap >= (0.65 if rb else 0.85),
        "experts' backfield share 50%+ (RB)": rb and (x.get("esh") or 0) >= 0.50,
        "rookie": (x.get("rookie") or 0) > 0,
        "first or second year": (x.get("yrs") or 0) <= 1,
        "drafted in the top 100": pick <= 100,
        "rookie or second year, top 100 pick": (x.get("yrs") or 0) <= 1 and pick <= 100,
        "undrafted or pick 200+": pick >= 200,
        "age 24 or under": x.get("age") is not None and x["age"] <= 24,
        "age 27+": x.get("age") is not None and x["age"] >= 27,
        "good offence: implied 24+": (x.get("implied") or 0) >= 24,
        "poor offence: implied under 20": 0 < (x.get("implied") or 0) < 20,
        "pass-first team (PROE above 0, season to date)": (x.get("proe") or 0) > 0,
        "Weeks 2-5": x["w"] <= 5,
        "Weeks 2-9": x["w"] <= 9,
        "Weeks 10+": x["w"] >= 10,
        "heavy last game (RB 18+ carries and targets / 9+ targets)": opp >= 18 if rb else opp >= 9,
        "expected points last game 15+": (x.get("lg_xfp") or 0) >= 15,
        "red-zone touches last game 3+": (x.get("lg_rz") or 0) >= 3,
        "big game: 10+ over the startable cut": (x.get("lg_cut") if x.get("lg_cut") is not None else -99) >= 10,
        "20+ points last game": (x.get("lg_pts") or 0) >= 20,
        "first starter's workload of his season last game": bool(x.get("lg_role")) and x.get("pre_role_n") == 0,
        "had a starter's workload before last game too": (x.get("pre_role_n") or 0) >= 1,
        "one game played": x.get("n_games", 0) <= 1,
        "experts rank him a rest-of-season starter (row's scrape)": x.get("rank_ros") is not None and x["rank_ros"] <= C.USABLE[pos],
        "experts rank him a starter this week (row's scrape)": x.get("rank_wk") is not None and x["rank_wk"] <= C.USABLE[pos],
        "experts: top 12 RB / 24 WR / 8 TE this week": x.get("rank_wk") is not None and x["rank_wk"] <= HIGH[pos],
        "our value 3+ over the starter cut": (x.get("over_cut") or -9) >= 3,
        "a gamble sign on the page (snap, usage, teammate out)": bool(set(x["trig"]) & {"snap", "usage", "mate_out"}),
    }
    return d


COMBOS = {
    "high in the cut + single heir": ("high in the cut (RB top 12 / WR top 24 / TE top 8 this week)", "single heir: our top back / receiver on his team"),
    "high in the cut + experts a starter this week": ("high in the cut (RB top 12 / WR top 24 / TE top 8 this week)", "experts rank him a starter this week (row's scrape)"),
    "high in the cut + experts a rest-of-season starter": ("high in the cut (RB top 12 / WR top 24 / TE top 8 this week)", "experts rank him a rest-of-season starter (row's scrape)"),
    "high in the cut + full-time snaps": ("high in the cut (RB top 12 / WR top 24 / TE top 8 this week)", "full-time snaps last game (RB 65%+ / WR,TE 85%+)"),
    "high in the cut + Weeks 2-9": ("high in the cut (RB top 12 / WR top 24 / TE top 8 this week)", "Weeks 2-9"),
    "high in the cut + top 100 pick": ("high in the cut (RB top 12 / WR top 24 / TE top 8 this week)", "drafted in the top 100"),
    "RB + starter out on a reserve list + single heir": ("RB", "starter out, on a reserve list", "single heir: our top back / receiver on his team"),
    "RB + starter out + lead share last game": ("RB", "starter out: a key teammate is out", "lead share last game (RB 60%+ carries / 25%+ targets)"),
    "RB + starter out on a reserve list + good offence": ("RB", "starter out, on a reserve list", "good offence: implied 24+"),
    "RB + high in the cut": ("RB", "high in the cut (RB top 12 / WR top 24 / TE top 8 this week)"),
    "RB + high in the cut + starter out": ("RB", "high in the cut (RB top 12 / WR top 24 / TE top 8 this week)", "starter out: a key teammate is out"),
    "RB + high in the cut + reserve list": ("RB", "high in the cut (RB top 12 / WR top 24 / TE top 8 this week)", "starter out, on a reserve list"),
    "no teammate out + full-time snaps (took the job)": ("no teammate out (he took the job)", "full-time snaps last game (RB 65%+ / WR,TE 85%+)"),
    "no teammate out + top 100 pick": ("no teammate out (he took the job)", "drafted in the top 100"),
    "top 100 pick, year 1-2 + full-time snaps": ("rookie or second year, top 100 pick", "full-time snaps last game (RB 65%+ / WR,TE 85%+)"),
    "experts a rest-of-season starter + full-time snaps": ("experts rank him a rest-of-season starter (row's scrape)", "full-time snaps last game (RB 65%+ / WR,TE 85%+)"),
    "experts a starter this week + rest-of-season starter": ("experts rank him a starter this week (row's scrape)", "experts rank him a rest-of-season starter (row's scrape)"),
}


def table(flags, fire, outcome="gobig", seasons=SEASONS):
    """A rule against the flags it does not fire on."""
    e = [x for x in flags if fire(x)]
    o = [x for x in flags if not fire(x)]
    if not e:
        return None
    k1, k0 = sum(1 for x in e if x[outcome]), sum(1 for x in o if x[outcome])
    per, better, worse = {}, 0, 0
    for s in seasons:
        es, al = [x for x in e if x["s"] == s], [x for x in flags if x["s"] == s]
        if not al:
            continue
        base = sum(1 for x in al if x[outcome]) / len(al)
        if es:
            r = sum(1 for x in es if x[outcome]) / len(es)
            per[s] = [len(es), round(r, 2), round(base, 2)]
            better += r > base
            worse += r < base
    pe, po = [x["ros_par"] for x in e], [x["ros_par"] for x in o]
    zp = None
    if len(pe) > 2 and len(po) > 2:
        se = math.sqrt(statistics.variance(pe) / len(pe) + statistics.variance(po) / len(po))
        zp = round((statistics.mean(pe) - statistics.mean(po)) / se, 1) if se else None
    b40e, b40o = sum(1 for x in e if x["big40"]), sum(1 for x in o if x["big40"])
    return {"n": len(e), "per_season": round(len(e) / len(seasons), 1), "hits": k1, "rate": round(k1 / len(e), 3),
            "ros_par_rest": round(statistics.mean(po), 1) if po else None, "z_points": zp,
            "big40": round(b40e / len(e), 3), "big40_rest": round(b40o / len(o), 3) if o else None, "z_big40": z2(b40e, len(e), b40o, len(o)),
            "z_changer": z2(sum(1 for x in e if x["changer"]), len(e), sum(1 for x in o if x["changer"]), len(o)),
            "false_alarms": round(1 - k1 / len(e), 3), "rest_rate": round(k0 / len(o), 3) if o else None,
            "recall": round(k1 / max(1, k1 + k0), 2), "z": z2(k1, len(e), k0, len(o)),
            "seasons": per, "win_or_tie": len(per) - worse, "of": len(per),
            "ros_par": round(statistics.mean(x["ros_par"] for x in e), 1),
            "lead": round(sum(1 for x in e if x["lead"]) / len(e), 3), "changer": round(sum(1 for x in e if x["changer"]) / len(e), 3)}


def rolling_logit(flags, names):
    """Ceiling check: ridge logistic on a few standardised inputs, each season predicted from earlier ones."""
    import numpy as np

    def X(rows):
        return np.array([[float(f(x)) for f in names.values()] for x in rows])
    preds = []
    for s in SEASONS[2:]:
        tr = [x for x in flags if x["s"] < s]
        te = [x for x in flags if x["s"] == s]
        if not te or sum(x["gobig"] for x in tr) < 5:
            continue
        A, y = X(tr), np.array([float(x["gobig"]) for x in tr])
        mu, sd = A.mean(0), A.std(0) + 1e-9
        A = (A - mu) / sd
        A = np.hstack([np.ones((len(A), 1)), A])
        b = np.zeros(A.shape[1])
        for _ in range(60):
            p = 1 / (1 + np.exp(-A @ b))
            W = p * (1 - p)
            H = A.T @ (A * W[:, None]) + 3.0 * np.eye(len(b))
            H[0, 0] -= 3.0
            g = A.T @ (y - p) - 3.0 * np.r_[0, b[1:]]
            b = b + np.linalg.solve(H, g)
        B = np.hstack([np.ones((len(te), 1)), (X(te) - mu) / sd])
        for x, p in zip(te, 1 / (1 + np.exp(-B @ b))):
            preds.append((float(p), x))
    return preds


def main():
    P, key = C.panel()
    P.sort(key=lambda x: (x["s"], x["w"]))
    C.rank_within(P, lambda x: True, "lr")
    hist = E.history_from_cache()
    xfp, rz, proe, ros, born = load_extra()
    game_at = {g: dict(gs) for g, gs in hist.games.items()}
    # the starter cut's value each week (the USABLE-th value among all players at the position)
    cutv = {}
    g_ = defaultdict(list)
    for x in P:
        g_[(x["s"], x["w"], x["pos"])].append(x["val"] or 0)
    for k, v in g_.items():
        v.sort(reverse=True)
        cutv[k] = v[C.USABLE[k[2]] - 1] if len(v) >= C.USABLE[k[2]] else 0.0

    def enrich(x):
        s, w, g, team = x["s"], x["w"], x["g"], x["team"]
        lw = x.get("lg_week")
        x["lg_xfp"] = xfp.get((s, lw, g)) if lw else None
        x["lg_rz"] = rz.get((s, lw, g), 0) if lw else None
        pr = [proe[(s, k, team)] for k in range(1, w) if (s, k, team) in proe]
        x["proe"] = (sum(a for a, _ in pr) / max(1, sum(n for _, n in pr))) if pr else None
        x["age"] = (s - born[g]) if g in born else None
        x["over_cut"] = (x["val"] or 0) - cutv[(s, w, x["pos"])]
        ms = x.get("mates") or []
        m = max(ms, key=lambda a: a["share"]) if ms else None
        if m:
            m = dict(m)
            tw = [k for k in hist.team_games.get((team, s), []) if k < w]
            miss = 0
            for k in reversed(tw):
                if (s, k) in game_at.get(m["g"], {}):
                    break
                miss += 1
            m["missed"] = miss
            pts = [gm["pts"] for (ss, k), gm in game_at.get(m["g"], {}).items() if ss == s and k < w]
            m["ppg"] = round(sum(pts) / len(pts), 1) if pts else None
            m["code"] = (ros.get((s, w, m["g"])) or (None, None))[1]
        x["key_mate"] = m
        return x

    def first_flags(is_fa):
        """The first week of his season he ranks as a starter on ANY row (go_big.first_weeks), kept when he is
        a free agent that week."""
        seen, out = set(), []
        for x in P:
            if (x["s"], x["sid"]) in seen:
                continue
            if x["lr"] <= C.USABLE[x["pos"]]:
                seen.add((x["s"], x["sid"]))
                if is_fa(x):
                    out.append(enrich(x))
        return out

    def proxy_fa(x):
        """panel.py's dated proxy, fixed: with no rest-of-season rank on last week's row (no scrape yet in
        Weeks 2-3) the preseason rank stands in; panel.py called those players free agents (Kelce, Week 3)."""
        ref = x["prev_ros"] if x["prev_ros"] is not None else x["rank_pre"]
        return ref is None or ref > FA_RANK[x["pos"]]

    res = {}
    old = first_flags(lambda x: x["fa"])
    res["proxy_fix"] = {"flags_old_proxy": len(old), "flags_fixed": None}
    flags_all = first_flags(proxy_fa)
    res["proxy_fix"]["flags_fixed"] = len(flags_all)
    last_played = outcomes(hist, flags_all)
    flags = [x for x in flags_all if x["testable"]]
    late = [x for x in flags_all if not x["testable"]]
    print("last played week by season", last_played)
    print(f"Go for it flags 2021-26 (free-agent proxy): {len(flags_all)}; testable (3+ team games left): {len(flags)}; late: {len(late)}")

    # ---------- 1. the target
    T = {}
    print("\n1. Go big outcomes among Go for it flags")
    print(f"{'':10s} {'flags':>5s} {'a season':>8s} | go big   n   a season | lead role 2/3 | changer | points over the cut, go big vs not")
    for pos in ("ALL",) + SKILL:
        f = [x for x in flags if pos == "ALL" or x["pos"] == pos]
        gb = [x for x in f if x["gobig"]]
        nb = [x for x in f if not x["gobig"]]
        T[pos] = {"flags": len(f), "per_season": round(len(f) / 6, 1), "gobig": len(gb), "gobig_per_season": round(len(gb) / 6, 1),
                  "rate": round(len(gb) / len(f), 3), "lead": round(sum(x["lead"] for x in f) / len(f), 3),
                  "changer": round(sum(x["changer"] for x in f) / len(f), 3),
                  "held": round(sum(x["n4_role"] >= 3 for x in f) / len(f), 3), "start2": round(sum(x["n4_start"] >= 2 for x in f) / len(f), 3),
                  "ros_par_gobig": round(statistics.mean(x["ros_par"] for x in gb), 1) if gb else None,
                  "ros_par_rest": round(statistics.mean(x["ros_par"] for x in nb), 1),
                  "ros_par_gobig_median": q([x["ros_par"] for x in gb], 0.5), "ros_par_rest_median": q([x["ros_par"] for x in nb], 0.5),
                  "by_season": {s: [sum(1 for x in f if x["s"] == s), sum(1 for x in gb if x["s"] == s)] for s in SEASONS}}
        r = T[pos]
        print(f"{pos:10s} {r['flags']:5d} {r['per_season']:8.1f} | {r['rate']:.3f} {r['gobig']:4d} {r['gobig_per_season']:6.1f}     | {r['lead']:.3f}         | {r['changer']:.3f}   | "
              f"{r['ros_par_gobig']} vs {r['ros_par_rest']} (median {r['ros_par_gobig_median']} vs {r['ros_par_rest_median']})  by season [flags, go big] {r['by_season']}")
    # the same outcome on every free-agent row (not only flags) and on unflagged free agents' first weeks
    res["target"] = T
    res["gobig_names"] = [{"s": x["s"], "w": x["w"], "name": x["name"], "pos": x["pos"], "team": x["team"], "own": x["own"], "lr": x["lr"],
                           "ros_rank": x["ros_rank"], "ros_ppg": x["ros_ppg"], "played": x["ros_played"], "left": x["left"], "ros_par": x["ros_par"],
                           "mate": (x["key_mate"] or {}).get("name") if (x["key_mate"] or {}).get("share", 0) >= C.KEY_SHARE[x["pos"]] else None,
                           "mate_long": bool(x["key_mate"] and x["key_mate"]["long"] and x["key_mate"]["share"] >= C.KEY_SHARE[x["pos"]]),
                           "rank_ros": x["rank_ros"], "rank_wk": x["rank_wk"], "pick": round(math.exp(x["pick"])) if x["pick"] is not None else None,
                           "yrs": x["yrs"], "lg_snap": x["lg_snap"], "lg_pts": x["lg_pts"]} for x in flags if x["gobig"]]
    print("\nGo big outcomes (flag week, our rank that week -> rest-of-season rank on points a game):")
    for r in res["gobig_names"]:
        print(f"  {r['s']} W{r['w']:2d} {r['name']:24s} {r['pos']} {r['team']:3s} ours {r['own']:5.1f} (#{r['lr']:2d}) -> #{r['ros_rank']:2d} {r['ros_ppg']:5.1f} a game, {r['played']}/{r['left']} games, "
              f"{r['ros_par']:5.1f} over the cut | out: {r['mate'] or '-'}{' (reserve)' if r['mate_long'] else ''} | experts ros {r['rank_ros']} wk {r['rank_wk']} | pick {r['pick']} yr {r['yrs']} | last game {r['lg_pts']} pts, snaps {r['lg_snap']}")

    # ---------- 3. every signal
    for x in flags_all:
        x["sig"] = signals(x)
        for name, parts in COMBOS.items():
            x["sig"][name] = all(x["sig"][p] for p in parts)
    names = list(flags[0]["sig"].keys())
    S = {}
    for grp, sel in (("ALL", lambda x: True), ("RB", lambda x: x["pos"] == "RB"), ("WR/TE", lambda x: x["pos"] != "RB")):
        f = [x for x in flags if sel(x)]
        base = sum(x["gobig"] for x in f) / len(f)
        print(f"\n3. Signals on {grp} flags (n {len(f)}, Go big base rate {base:.3f}); rule vs the flags it doesn't fire on")
        print(f"{'signal':62s} {'n':>4s} {'/yr':>5s} {'hits':>4s} {'rate':>5s} {'rest':>5s} {'recall':>6s} {'z':>5s} {'w/t':>4s} | lead changer pts-over-cut | by season [n, rate, base]")
        rows_ = {}
        for nm in names:
            if grp != "ALL" and nm in ("RB", "WR", "TE"):
                continue
            t = table(f, lambda x, nm=nm: x["sig"][nm])
            if not t or t["n"] < 8 or t["n"] > len(f) - 8:
                continue
            rows_[nm] = t
        for nm, t in sorted(rows_.items(), key=lambda kv: -(kv[1]["z"] or 0)):
            print(f"{nm[:62]:62s} {t['n']:4d} {t['per_season']:5.1f} {t['hits']:4d} {t['rate']:5.2f} {t['rest_rate']:5.2f} {t['recall']:6.2f} {str(t['z']):>5s} {t['win_or_tie']}/{t['of']} | "
                  f"{t['lead']:.2f} {t['changer']:.2f} {t['ros_par']:5.1f} v {t['ros_par_rest']:5.1f} z {t['z_points']} | 40+: {t['big40']:.2f} v {t['big40_rest']:.2f} z {t['z_big40']} | {' '.join(f'{s % 100}:{v[0]},{v[1]:.2f},{v[2]:.2f}' for s, v in t['seasons'].items())}")
        S[grp] = {"n": len(f), "base": round(base, 3), "tests": len(rows_), "rules": rows_}
    res["signals"] = S

    # ---------- ceiling: the absent starter's real absence (not dated), and a rolling-origin model
    k = [x for x in flags if x["sig"]["starter out: a key teammate is out"] and x.get("mate_n4")]
    longm = [x for x in k if x["mate_missed4"] >= min(3, x["mate_n4"])]
    shortm = [x for x in k if x["mate_missed4"] < min(3, x["mate_n4"])]
    res["hindsight_absence"] = {
        "starter_out_flags": len(k), "starter_missed_3_of_next_4": len(longm),
        "gobig_long": round(sum(x["gobig"] for x in longm) / max(1, len(longm)), 3), "gobig_short": round(sum(x["gobig"] for x in shortm) / max(1, len(shortm)), 3),
        "z": z2(sum(x["gobig"] for x in longm), len(longm), sum(x["gobig"] for x in shortm), len(shortm)),
        "reserve_list_missed_3_of_4": round(sum(1 for x in k if x["key_mate"]["long"] and x["mate_missed4"] >= min(3, x["mate_n4"])) / max(1, sum(1 for x in k if x["key_mate"]["long"])), 2),
        "not_reserve_missed_3_of_4": round(sum(1 for x in k if not x["key_mate"]["long"] and x["mate_missed4"] >= min(3, x["mate_n4"])) / max(1, sum(1 for x in k if not x["key_mate"]["long"])), 2),
        "ros_par_long": round(statistics.mean(x["ros_par"] for x in longm), 1) if longm else None,
        "ros_par_short": round(statistics.mean(x["ros_par"] for x in shortm), 1) if shortm else None}
    print("\nCeiling (hindsight, NOT dated): the absent starter really missed 3 of the team's next 4 games:", res["hindsight_absence"])
    feats = {"over_cut": lambda x: x["over_cut"], "high": lambda x: x["sig"]["high in the cut (RB top 12 / WR top 24 / TE top 8 this week)"],
             "rb": lambda x: x["pos"] == "RB", "te": lambda x: x["pos"] == "TE",
             "ros_starter": lambda x: x["sig"]["experts rank him a rest-of-season starter (row's scrape)"],
             "log_ros": lambda x: math.log(min(x["rank_ros"] or 120, 120)), "snap": lambda x: x.get("lg_snap") or 0.0,
             "key_out": lambda x: x["sig"]["starter out: a key teammate is out"], "reserve": lambda x: x["sig"]["starter out, on a reserve list"],
             "top100": lambda x: x["sig"]["drafted in the top 100"], "young": lambda x: x["sig"]["first or second year"],
             "week": lambda x: x["w"], "implied": lambda x: x.get("implied") or 22.0, "lg_cut": lambda x: x.get("lg_cut") or 0.0}
    try:
        pr = rolling_logit(flags, feats)
        pr.sort(key=lambda t: -t[0])
        n = len(pr)
        base = sum(x["gobig"] for _, x in pr) / n
        top = {f"top {int(f * 100)}%": [int(n * f), round(sum(x["gobig"] for _, x in pr[:int(n * f)]) / int(n * f), 3)] for f in (0.1, 0.2, 0.33)}
        pos_, neg_ = [p for p, x in pr if x["gobig"]], [p for p, x in pr if not x["gobig"]]
        auc = sum((a > b) + 0.5 * (a == b) for a in pos_ for b in neg_) / max(1, len(pos_) * len(neg_))
        res["model"] = {"n": n, "seasons": "2023-26 predicted from earlier seasons", "base": round(base, 3), "auc": round(auc, 3), "top": top}
        print("Rolling-origin logistic (14 inputs), 2023-26:", res["model"])
    except ImportError:
        print("numpy missing: model ceiling skipped")

    # ---------- the market's own "go big" class, whether or not he is a Go for it flag:
    # an RB whose key teammate (40%+ of the carries) is on a reserve list, and our top back on the team
    def heir(x):
        m = max(x.get("mates") or [], key=lambda a: a["share"], default=None)
        return x["pos"] == "RB" and m is not None and m["share"] >= C.KEY_SHARE["RB"] and m["long"] and x.get("tm_rank") == 1

    def heir_eps(is_fa):
        seen, out = set(), []
        for x in P:
            if (x["s"], x["sid"]) not in seen and heir(x) and is_fa(x):
                seen.add((x["s"], x["sid"]))
                out.append(enrich(x))
        return out
    he = heir_eps(proxy_fa)
    outcomes(hist, he)
    het = [x for x in he if x["testable"]]
    fl_keys = {(x["s"], x["sid"]): x["w"] for x in flags_all}
    rbf = [x for x in flags if x["pos"] == "RB"]
    res["heir_class"] = {
        "n": len(he), "testable": len(het), "per_season": round(len(het) / 6, 1),
        "also_a_flag_that_week": sum(1 for x in het if fl_keys.get((x["s"], x["sid"])) == x["w"]),
        "flagged_earlier": sum(1 for x in het if fl_keys.get((x["s"], x["sid"]), 99) < x["w"]),
        "gobig": [sum(x["gobig"] for x in het), len(het)], "big40": sum(x["big40"] for x in het),
        "lead": round(sum(x["lead"] for x in het) / len(het), 3), "changer": round(sum(x["changer"] for x in het) / len(het), 3),
        "held": round(sum(x["n4_role"] >= 3 for x in het) / len(het), 3),
        "ros_par_mean": round(statistics.mean(x["ros_par"] for x in het), 1), "ros_par_median": q([x["ros_par"] for x in het], 0.5),
        "rb_flags": {"n": len(rbf), "gobig": sum(x["gobig"] for x in rbf), "big40": sum(x["big40"] for x in rbf),
                     "ros_par_mean": round(statistics.mean(x["ros_par"] for x in rbf), 1)},
        "z_gobig_vs_rb_flags": z2(sum(x["gobig"] for x in het), len(het), sum(x["gobig"] for x in rbf), len(rbf)),
        "mate_missed_3_of_4": round(sum(1 for x in het if x.get("mate_n4") and x["mate_missed4"] >= min(3, x["mate_n4"])) / len(het), 2),
        "names_gobig": [f"{x['s']} W{x['w']} {x['name']}" for x in het if x["gobig"]],
        "by_season": {s_: [sum(1 for x in het if x["s"] == s_), sum(1 for x in het if x["s"] == s_ and x["gobig"])] for s_ in SEASONS}}
    print("\nThe market's class (RB, starter on a reserve list, our top back there; flag or not), league-wide:", json.dumps(res["heir_class"]))

    # ---------- 2/4. this league: its claims on Go for it flags, and the rules
    RF = {tuple(x) for x in json.loads((C.OUT / "real_fa.json").read_text())}
    R = json.loads((C.OUT / "recon.json").read_text())
    claim = {}
    for c in R:
        if c.get("row_week") and "own" in c:
            kk = (c["season"], c["row_week"], c["pid"])
            if kk not in claim or c["bid"] > claim[kk]["bid"]:
                claim[kk] = c
    # real free agents: the pool on the Tuesday, plus anyone claimed for that week (dropped and claimed mid-week)
    real_rows = [x for x in P if (x["s"], x["w"], x["sid"]) in RF or (x["s"], x["w"], x["sid"]) in claim]
    real_keys = {(x["s"], x["w"], x["sid"]) for x in real_rows}
    lf_all = first_flags(lambda x: (x["s"], x["w"], x["sid"]) in real_keys)
    outcomes(hist, lf_all)
    for x in lf_all:
        x["sig"] = signals(x)
        for name, parts in COMBOS.items():
            x["sig"][name] = all(x["sig"][p] for p in parts)
        c = claim.get((x["s"], x["w"], x["sid"]))
        x["bid"] = c["bid"] if c else None
        x["teams"] = c["teams_bidding"] if c else 0
    seasons_n = len({(x["s"], x["w"]) for x in real_rows}) / 16.0
    res["league_seasons"] = round(seasons_n, 2)
    # the league's biggest claims: were they flags, and what did they do
    bigs = []
    flag_at = {(x["s"], x["sid"]): x for x in lf_all}
    for c in sorted(R, key=lambda c: -c["bid"]):
        if c["bid"] < 50 or c["drafted_round"] is not None:
            continue
        f = flag_at.get((c["season"], c["pid"]))
        row = key.get((c["season"], c.get("row_week"), c["pid"]))
        if row is not None and "key_mate" not in row:
            enrich(row)
            outcomes(hist, [row])
            row["sig"] = signals(row)
        b = {"season": c["season"], "week": c.get("row_week"), "name": c["name"], "pos": c["pos"], "bid": c["bid"], "teams": c["teams_bidding"], "second": c["second"],
             "flag_week": f["w"] if f else None, "flag_at_claim": bool(f and f["w"] == c.get("row_week")),
             "our_rank": row and row["lr"], "own": row and row["own"]}
        if row is not None:
            b.update(gobig=row["gobig"], testable=row["testable"], ros_rank=row["ros_rank"], ros_ppg=row["ros_ppg"], played=row["ros_played"], left=row["left"],
                     ros_par=row["ros_par"], signs=[n for n in ("high in the cut (RB top 12 / WR top 24 / TE top 8 this week)", "starter out: a key teammate is out",
                                                               "starter out, on a reserve list", "single heir: our top back / receiver on his team",
                                                               "experts rank him a rest-of-season starter (row's scrape)", "experts rank him a starter this week (row's scrape)",
                                                               "drafted in the top 100", "full-time snaps last game (RB 65%+ / WR,TE 85%+)") if row["sig"][n]],
                     rank_ros=row["rank_ros"], rank_wk=row["rank_wk"])
        bigs.append(b)
    res["league_big_claims"] = bigs
    print("\n2. This league's undrafted $50+ claims against the tiers")
    for b in bigs:
        print(f"  {b['season']} W{b['week']} {b['name']:18s} {b['pos']} ${b['bid']:3d} ({b['teams']} teams, 2nd ${b['second']}) | Go for it flag: {'that week' if b['flag_at_claim'] else ('W%s' % b['flag_week'] if b['flag_week'] else 'never')}"
              f" (our rank #{b['our_rank']}, {b['own']}) | Go big outcome: {b.get('gobig')} (#{b.get('ros_rank')}, {b.get('ros_ppg')} a game, {b.get('played')}/{b.get('left')} games, {b.get('ros_par')} over the cut)"
              f" | experts ros {b.get('rank_ros')} wk {b.get('rank_wk')} | {'; '.join(s[:28] for s in b.get('signs', []))}")

    L = {}
    lf = [x for x in lf_all if x["testable"]]
    print(f"\n4. This league 2023-26 ({seasons_n:.1f} seasons): Go for it flags on real free agents {len(lf_all)} ({len(lf)} testable); bids by rule")
    rules = ["(every Go for it flag)", "RB", "WR", "TE"] + [n for n in names if n not in ("RB", "WR", "TE")]
    print(f"{'rule':62s} {'n':>3s} {'/yr':>4s} claimed  median  p75  p90  max | 3+ teams | wins at $50 $100 $150 | go big  pts over cut (mean, median) | $ a point at $50 / $100")
    for nm in rules:
        f = lf_all if nm.startswith("(") else [x for x in lf_all if x["sig"][nm]]
        if len(f) < 4:
            continue
        ft = [x for x in f if x["testable"]]
        bids = [x["bid"] for x in f if x["bid"] is not None]
        par = [x["ros_par"] for x in f]
        row = {"n": len(f), "per_season": round(len(f) / seasons_n, 1), "claimed": round(len(bids) / len(f), 2),
               "median": q(bids, 0.5), "p75": q(bids, 0.75), "p90": q(bids, 0.9), "max": max(bids) if bids else None,
               "teams3": round(sum(1 for x in f if x["teams"] >= 3) / len(f), 2),
               "wins": {str(B): round(sum(1 for x in f if (x["bid"] if x["bid"] is not None else -1) < B) / len(f), 2) for B in (25, 38, 50, 75, 100, 150)},
               "gobig": round(sum(x["gobig"] for x in ft) / len(ft), 2) if ft else None, "gobig_n": [sum(x["gobig"] for x in ft), len(ft)],
               "ros_par_mean": round(statistics.mean(par), 1), "ros_par_median": q(par, 0.5),
               "dollars_per_point": {str(B): round(B * len(f) / max(1.0, sum(par)), 2) for B in (25, 38, 50, 100, 150)}}
        L[nm] = row
        print(f"{nm[:62]:62s} {row['n']:3d} {row['per_season']:4.1f} {row['claimed']:.2f}    ${row['median']}  ${row['p75']}  ${row['p90']}  ${row['max']} | {row['teams3']:.2f} | "
              f"{row['wins']['50']:.2f} {row['wins']['100']:.2f} {row['wins']['150']:.2f} | {row['gobig']} {row['gobig_n']}  {row['ros_par_mean']}, {row['ros_par_median']} | {row['dollars_per_point']['50']} / {row['dollars_per_point']['100']}")
    res["league_rules"] = L
    # the market's class on this league's real free agents: bids
    lhe = heir_eps(lambda x: (x["s"], x["w"], x["sid"]) in real_keys)
    outcomes(hist, lhe)
    for x in lhe:
        c = claim.get((x["s"], x["w"], x["sid"]))
        x["bid"], x["teams"] = (c["bid"] if c else None), (c["teams_bidding"] if c else 0)
    bids = [x["bid"] for x in lhe if x["bid"] is not None]
    res["league_heir_class"] = {
        "n": len(lhe), "per_season": round(len(lhe) / seasons_n, 1), "claimed": round(len(bids) / max(1, len(lhe)), 2),
        "median": q(bids, 0.5), "p75": q(bids, 0.75), "p90": q(bids, 0.9), "max": max(bids) if bids else None,
        "wins": {str(B): round(sum(1 for x in lhe if (x["bid"] if x["bid"] is not None else -1) < B) / max(1, len(lhe)), 2) for B in (25, 38, 50, 75, 100, 150)},
        "gobig": [sum(x["gobig"] for x in lhe if x["testable"]), sum(1 for x in lhe if x["testable"])],
        "ros_par_mean": round(statistics.mean(x["ros_par"] for x in lhe), 1) if lhe else None, "ros_par_median": q([x["ros_par"] for x in lhe], 0.5),
        "rows": [[x["s"], x["w"], x["name"], x["bid"], x["teams"], x["gobig"], x["ros_par"], (x["key_mate"] or {}).get("name")] for x in lhe]}
    print("\nThe market's class on this league's real free agents:", json.dumps(res["league_heir_class"]))
    # replication of the best dated proxies on this league's real free agents (overlaps the proxy sample in 2023-26)
    rep = {}
    for nm in ("rookie", "first or second year", "rookie or second year, top 100 pick", "drafted in the top 100", "age 24 or under",
               "starter out, on a reserve list", "experts rank him a rest-of-season starter (row's scrape)"):
        rep[nm] = table(lf, lambda x, nm=nm: x["sig"][nm], seasons=(2023, 2024, 2025, 2026))
        t = rep[nm]
        if t:
            print(f"  league real FA | {nm[:48]:48s} n {t['n']:3d} go big {t['rate']:.2f} v {t['rest_rate']:.2f} z {t['z']} w/t {t['win_or_tie']}/{t['of']} | points {t['ros_par']} v {t['ros_par_rest']} z {t['z_points']} | 40+ {t['big40']} v {t['big40_rest']} z {t['z_big40']}")
    res["league_replication"] = rep
    # FAAB left unspent at the end of each team-season (what a dollar not bid is really worth)
    claims_all = json.loads((C.OUT / "claims.json").read_text())
    spent = defaultdict(float)
    for c in claims_all:
        if c["won"]:
            spent[(c["season"], c["roster"])] += c["bid"] or 0
    left = sorted(250 - v for (s_, _), v in spent.items() if s_ < 2026)
    paid = [c for c in R if c["bid"] > 0 and "own" in c]
    res["faab"] = {"team_seasons_2023_25": len(left), "unspent_median": q(left, 0.5), "unspent_p25": q(left, 0.25), "unspent_p75": q(left, 0.75),
                   "unspent_50_plus": round(sum(1 for v in left if v >= 50) / len(left), 2), "unspent_100_plus": round(sum(1 for v in left if v >= 100) / len(left), 2),
                   "dollars_per_point_all_paid": round(sum(c["bid"] for c in paid) / sum(c["ros_par"] for c in paid), 2)}
    print("\nFAAB left at season end (2023-25 team-seasons):", res["faab"])
    # what a Go big was worth, league-wide, in points and in this league's dollars
    ordinary = [c for c in R if 0 < c["bid"] < 30 and "own" in c]
    rate = sum(c["bid"] for c in ordinary) / sum(c["ros_par"] for c in ordinary)
    gb, nb = [x for x in flags if x["gobig"]], [x for x in flags if not x["gobig"]]
    res["worth"] = {"dollars_per_point_ordinary_claims": round(rate, 2),
                    "gobig_ros_par_mean": round(statistics.mean(x["ros_par"] for x in gb), 1), "rest_ros_par_mean": round(statistics.mean(x["ros_par"] for x in nb), 1),
                    "flag_ros_par_mean": round(statistics.mean(x["ros_par"] for x in flags), 1),
                    "gobig_worth_at_ordinary_rate": round(rate * statistics.mean(x["ros_par"] for x in gb)),
                    "flag_worth_at_ordinary_rate": round(rate * statistics.mean(x["ros_par"] for x in flags)),
                    "by_pos": {p: {"gobig": round(statistics.mean(x["ros_par"] for x in gb if x["pos"] == p), 1),
                                   "flag": round(statistics.mean(x["ros_par"] for x in flags if x["pos"] == p), 1),
                                   "p_gobig": round(sum(1 for x in gb if x["pos"] == p) / sum(1 for x in flags if x["pos"] == p), 3)} for p in SKILL}}
    print("\nWorth:", json.dumps(res["worth"]))
    res["late_flags"] = {"n": len(late), "start_half": round(sum(1 for x in late if x["n4"] and x["n4_start"] >= (x["n4"] + 1) // 2) / max(1, len(late)), 2)}
    (C.OUT / "gobig.json").write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
