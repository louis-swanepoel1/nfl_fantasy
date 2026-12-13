"""Steps 3-4: do the candidate triggers find the season changers, and what bid wins them?

    python3 scripts/dev/faab_breakouts/triggers.py      # -> out/results.json, prints the tables

A. League-wide, 2021-26 (free-agent proxy rows; outcomes need 3+ team games left): for each trigger, the
   first week it fires for a player in a season (an episode), how often he then held a starter's workload
   in 3 of his next 4 team games ("held"), scored 2+ startable games in them ("start2"), or was startable
   in half of the rest of the season, 3+ games ("changer"); each against every free-agent row at the
   position, pooled and by season. z: two proportions, seasons as given (no fit: thresholds are fixed).
B. This league, 2023-26 (the real free-agent pool before each week's first run): how often a firing was
   claimed that week and for how much; how many of the season-changer claims fired it, and how many weeks
   before the claim it first fired.
C. Bid rule: on the claims a trigger fired on, the winning bids (share of the $250 budget and of the
   winner's FAAB left) and what a fixed share would have won.
D. Is our number slow? own value against the points he scored that week, on trigger rows.
"""
from __future__ import annotations
import json, math, statistics, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

SEASONS = (2021, 2022, 2023, 2024, 2025, 2026)
BIG, MASSIVE = 30, 50          # winning bid: 12% and 20% of the $250 budget
TRIG = {
    "snap (page today)": lambda t: "snap" in t,
    "usage (page today)": lambda t: "usage" in t,
    "teammate out (page today)": lambda t: "mate_out" in t,
    "any sign today": lambda t: "spike" in t,
    "role: first starter's workload": lambda t: "role" in t,
    "big game (10+ over the cut)": lambda t: "big" in t,
    "heir: key teammate out, he's next": lambda t: "heir" in t,
    "our top 1 free agent": lambda t: "top1" in t,
    "our top 3 free agent": lambda t: "top3" in t,
    "top 3 + any sign today": lambda t: "top3" in t and "spike" in t,
    "GO: top 3 + role/heir/big/snap/usage": lambda t: "top3" in t and "reason+" in t,
    "GO strict: top 3 + role/heir/big": lambda t: "top3" in t and "reason" in t,
    "GO top 1: top 1 + a reason": lambda t: "top1" in t and "reason+" in t,
    "top 3, no reason": lambda t: "top3" in t and "reason+" not in t,
    "heir, teammate on a reserve list": lambda t: "heir_long" in t,
    "STARTER: we'd start him (any position)": lambda t: "starter" in t,
    "STARTER RB": lambda t: "starter" in t and "RB" in t,
    "STARTER WR/TE": lambda t: "starter" in t and "RB" not in t,
    "STARTER + a reason": lambda t: "starter" in t and "reason+" in t,
    "STARTER RB + a reason": lambda t: "starter" in t and "reason+" in t and "RB" in t,
}
GO = "GO: top 3 + role/heir/big/snap/usage"
HELD = lambda x: x["n4_role"] >= 3          # noqa: E731
START2 = lambda x: x["n4_start"] >= 2       # noqa: E731
CHANGER = lambda x: x["ros_start"] >= max(3, (x["ros_games"] + 1) // 2)   # noqa: E731
OUTCOMES = {"held": HELD, "start2": START2, "changer": CHANGER}


def z2(k1, n1, k0, n0):
    if not n1 or not n0:
        return None
    p1, p0 = k1 / n1, k0 / n0
    p = (k1 + k0) / (n1 + n0)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n0))
    return round((p1 - p0) / se, 1) if se else None


def episodes(rows, fn, rank_field):
    """First firing per player-season (rows sorted by week)."""
    seen, out = set(), []
    for x in rows:
        if (x["s"], x["sid"]) in seen:
            continue
        if fn(C.signs(x, rank_field)):
            seen.add((x["s"], x["sid"]))
            out.append(x)
    return out


def q(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(p * len(v)))] if v else None


def main():
    P, key = C.panel()
    P.sort(key=lambda x: (x["s"], x["w"]))
    C.rank_within(P, lambda x: True, "lr")
    _signs = C.signs
    C.signs = lambda x, rf="rk": _signs(x, rf) | {x["pos"]}
    res = {}
    # ---------------- A. league-wide outcomes
    fa = [x for x in P if x["fa"] and x["n4"] >= 3]
    for x in fa:
        x["rkp"] = x.get("fa_rank")
    A = {}
    print("A. League-wide 2021-26, free-agent proxy, first firing per player-season")
    print(f"{'trigger':40s} {'pos':3s} {'n':>5s} {'/season':>7s} | held  start2 changer | base held start2 changer | z held, start2 | seasons better (held)")
    for name, fn in TRIG.items():
        ep = episodes(fa, lambda t: fn(t), "rkp")
        for pos in ("ALL", "RB", "WR", "TE"):
            e = [x for x in ep if pos == "ALL" or x["pos"] == pos]
            b = [x for x in fa if pos == "ALL" or x["pos"] == pos]
            if not e:
                continue
            row = {"n": len(e), "per_season": round(len(e) / len(SEASONS), 1)}
            for o, f in OUTCOMES.items():
                k1, k0 = sum(map(f, e)), sum(map(f, b))
                row[o] = round(k1 / len(e), 3)
                row["base_" + o] = round(k0 / len(b), 3)
                row["z_" + o] = z2(k1, len(e), k0, len(b))
            per = {}
            for s in SEASONS:
                es, bs = [x for x in e if x["s"] == s], [x for x in b if x["s"] == s]
                if es:
                    per[s] = [len(es), round(sum(map(HELD, es)) / len(es), 2), round(sum(map(HELD, bs)) / len(bs), 2),
                              round(sum(map(START2, es)) / len(es), 2)]
            row["seasons"] = per
            row["better"] = sum(1 for v in per.values() if v[1] > v[2])
            row["par4"] = round(statistics.mean(x["n4_par"] for x in e), 1)
            row["ros_par"] = round(statistics.mean(x["ros_par"] for x in e), 1)
            A[f"{name}|{pos}"] = row
            print(f"{name:40s} {pos:3s} {row['n']:5d} {row['per_season']:7.1f} | {row['held']:.2f}  {row['start2']:.2f}   {row['changer']:.2f}   | "
                  f"{row['base_held']:.2f} {row['base_start2']:.2f} {row['base_changer']:.2f} | {row['z_held']}, {row['z_start2']} | {row['better']}/{len(per)}")
    res["A"] = A
    # GO against "top 3, no reason" (does the reason add to the model's rank?) on firings, not episodes
    go = [x for x in fa if TRIG["GO: top 3 + role/heir/big/snap/usage"](C.signs(x, "rkp"))]
    no = [x for x in fa if TRIG["top 3, no reason"](C.signs(x, "rkp"))]
    res["A_go_vs_plain_top3"] = {o: {"go": round(sum(map(f, go)) / len(go), 3), "plain": round(sum(map(f, no)) / len(no), 3),
                                     "n_go": len(go), "n_plain": len(no), "z": z2(sum(map(f, go)), len(go), sum(map(f, no)), len(no))}
                                 for o, f in OUTCOMES.items()}
    print("GO rows vs top-3 rows with no reason:", res["A_go_vs_plain_top3"])

    # ---------------- B. this league
    RF = {tuple(x) for x in json.loads((C.OUT / "real_fa.json").read_text())}
    real = [x for x in P if (x["s"], x["w"], x["sid"]) in RF]
    C.rank_within(P, lambda x: (x["s"], x["w"], x["sid"]) in RF, "rk")
    R = [c for c in json.loads((C.OUT / "recon.json").read_text())]
    claim = {}
    for c in R:
        if c.get("row_week") and "own" in c:
            k = (c["season"], c["row_week"], c["pid"])
            if k not in claim or c["bid"] > claim[k]["bid"]:
                claim[k] = c
    # a claimed player's rank: among the real pool at the run (recon's pos_rank), since he may have been dropped mid-week
    for k, c in claim.items():
        key[k]["rk"] = c["pos_rank"]
    changers = [c for c in R if c["bid"] >= BIG and c["drafted_round"] is None]
    all_big = [c for c in R if c["bid"] >= BIG]
    res["B_counts"] = {}
    for s in (2023, 2024, 2025, 2026):
        cs = [c for c in R if c["season"] == s]
        res["B_counts"][s] = {
            "skill_claims": len(cs), "paid": sum(1 for c in cs if c["bid"] > 0),
            "big_30": sum(1 for c in cs if c["bid"] >= BIG), "massive_50": sum(1 for c in cs if c["bid"] >= MASSIVE),
            "undrafted_big_30": sum(1 for c in cs if c["bid"] >= BIG and c["drafted_round"] is None),
            "undrafted_massive_50": sum(1 for c in cs if c["bid"] >= MASSIVE and c["drafted_round"] is None),
            "contested_3plus": sum(1 for c in cs if c["teams_bidding"] >= 3),
            "names_50": [f"{c['name']} ${c['bid']}" for c in sorted(cs, key=lambda c: -c["bid"]) if c["bid"] >= MASSIVE and c["drafted_round"] is None]}
    print("\nB. counts", json.dumps(res["B_counts"], indent=1))
    weeks = len({(x["s"], x["w"]) for x in real})
    seasons_n = weeks / 16.0
    B = {}
    print(f"\nB. This league 2023-26 ({weeks} weeks): firings on real free agents; claims; recall of season changers (undrafted, ${BIG}+: {len(changers)}; ${MASSIVE}+: {sum(1 for c in changers if c['bid'] >= MASSIVE)})")
    print(f"{'trigger':40s} {'fire/wk':>7s} {'ep/season':>9s} | claimed  median$  $15+   $30+ | recall $30+  $50+ | first fired before the claim: weeks early (mean), share early")
    for name, fn in TRIG.items():
        fire = [x for x in real if fn(C.signs(x, "rk"))]
        if not fire:
            continue
        ep = episodes(real, fn, "rk")
        cl = [claim[(x["s"], x["w"], x["sid"])]["bid"] for x in fire if (x["s"], x["w"], x["sid"]) in claim]
        first = {}
        for x in fire:
            first.setdefault((x["s"], x["sid"]), x["w"])
        rec, lead = [], []
        for c in changers:
            if "own" not in c:
                rec.append(False)
                continue
            hit = fn(C.signs(key[(c["season"], c["row_week"], c["pid"])], "rk"))
            f0 = first.get((c["season"], c["pid"]))
            early = f0 is not None and f0 < c["row_week"]
            rec.append(hit or early)
            if hit or early:
                lead.append(c["row_week"] - min(f0, c["row_week"]) if f0 is not None else 0)
        rm = [r for r, c in zip(rec, changers) if c["bid"] >= MASSIVE]
        row = {"fire_per_week": round(len(fire) / weeks, 1), "episodes_per_season": round(len(ep) / seasons_n, 1),
               "claimed": round(len(cl) / len(fire), 3), "median_bid": q(cl, 0.5),
               "bid15": round(sum(1 for v in cl if v >= 15) / len(fire), 3), "bid30": round(sum(1 for v in cl if v >= BIG) / len(fire), 3),
               "recall30": [sum(rec), len(rec)], "recall50": [sum(rm), len(rm)],
               "lead_mean": round(statistics.mean(lead), 2) if lead else None, "lead_early": round(sum(1 for v in lead if v > 0) / len(lead), 2) if lead else None}
        B[name] = row
        print(f"{name:40s} {row['fire_per_week']:7.1f} {row['episodes_per_season']:9.1f} | {row['claimed']:.2f}   {str(row['median_bid']):>6s}  {row['bid15']:.3f}  {row['bid30']:.3f} | "
              f"{sum(rec)}/{len(rec)}  {sum(rm)}/{len(rm)} | {row['lead_mean']} , {row['lead_early']}")
    res["B"] = B

    # what the page had on each season changer
    table = []
    for c in sorted(all_big, key=lambda c: (c["season"], c["ts"], -c["bid"])):
        if "own" not in c:
            table.append({"season": c["season"], "week": c["run_week"], "name": c["name"], "pos": c["pos"], "bid": c["bid"], "no_row": True,
                          "undrafted": c["drafted_round"] is None, "teams": c["teams_bidding"], "second": c["second"]})
            continue
        x = key[(c["season"], c["row_week"], c["pid"])]
        t = C.signs(x, "rk")
        table.append({"season": c["season"], "week": c["row_week"], "name": c["name"], "pos": c["pos"], "bid": c["bid"],
                      "share_left": round(c["share_left"], 2) if c.get("share_left") else None,
                      "teams": c["teams_bidding"], "second": c["second"], "undrafted": c["drafted_round"] is None,
                      "own": x["own"], "val": x["val"], "sleeper": x["sleeper"], "rank": c["pos_rank"], "rank_all": c["all_rank"],
                      "signs_today": sorted(t & {"snap", "usage", "mate_out"}), "new": sorted(t & {"role", "big", "heir"}),
                      "go": TRIG["GO: top 3 + role/heir/big/snap/usage"](t),
                      "lg_pts": x["lg_pts"], "lg_snap": x["lg_snap"], "n_games": x["n_games"],
                      "held": x["n4_role"], "start4": x["n4_start"], "ros_start": x["ros_start"], "ros_games": x["ros_games"], "ros_par": x["ros_par"],
                      "bv_class": c.get("bv_class"), "bv_new": c.get("bv_new"), "status": x["status"], "mate": x["mate"] if x["mate_share"] >= 0.15 else None})
    res["B_table"] = table
    und = [r for r in table if r["undrafted"] and not r.get("no_row")]
    res["B_summary"] = {
        "changers": len(changers), "with_row": len(und),
        "rank_top1": sum(1 for r in und if r["rank"] <= 1), "rank_top3": sum(1 for r in und if r["rank"] <= 3), "rank_top5": sum(1 for r in und if r["rank"] <= 5),
        "any_sign_today": sum(1 for r in und if r["signs_today"]), "go": sum(1 for r in und if r["go"]),
        "massive": sum(1 for r in und if r["bid"] >= MASSIVE), "massive_top3": sum(1 for r in und if r["bid"] >= MASSIVE and r["rank"] <= 3),
        "massive_sign": sum(1 for r in und if r["bid"] >= MASSIVE and r["signs_today"]), "massive_go": sum(1 for r in und if r["bid"] >= MASSIVE and r["go"]),
        "bv_joined": sum(1 for r in und if r["bv_new"] is not None),
        "bv_new_beats_winner": sum(1 for r in und if r["bv_new"] is not None and r["bv_new"] > r["bid"]),
        "bv_new_median": q([r["bv_new"] for r in und if r["bv_new"] is not None], 0.5),
        "bv_bid_median": q([r["bid"] for r in und if r["bv_new"] is not None], 0.5)}
    print("\nB summary", res["B_summary"])

    # ---------------- C. bids
    Cc = {}
    print("\nC. Winning bids on the claims a trigger fired on (this league 2023-26; share of the $250 budget)")
    groups = {"every paid RB/WR/TE claim": lambda c, t: c["bid"] > 0,
              "GO fired": lambda c, t: TRIG["GO: top 3 + role/heir/big/snap/usage"](t),
              "GO fired, RB": lambda c, t: c["pos"] == "RB" and TRIG["GO: top 3 + role/heir/big/snap/usage"](t),
              "GO fired, WR/TE": lambda c, t: c["pos"] != "RB" and TRIG["GO: top 3 + role/heir/big/snap/usage"](t),
              "GO top 1": lambda c, t: TRIG["GO top 1: top 1 + a reason"](t),
              "GO fired, 3+ teams bid": lambda c, t: c["teams_bidding"] >= 3 and TRIG["GO: top 3 + role/heir/big/snap/usage"](t),
              "GO fired, Weeks 2-9": lambda c, t: c["row_week"] <= 9 and TRIG["GO: top 3 + role/heir/big/snap/usage"](t),
              "GO fired, Weeks 10-17": lambda c, t: c["row_week"] >= 10 and TRIG["GO: top 3 + role/heir/big/snap/usage"](t),
              "top 3, no reason": lambda c, t: TRIG["top 3, no reason"](t),
              "any sign today, not top 3": lambda c, t: "spike" in t and "top3" not in t}
    for name, g in groups.items():
        cs = [c for k, c in claim.items() if g(c, C.signs(key[k], "rk"))]
        if not cs:
            continue
        bids = [c["bid"] for c in cs]
        row = {"n": len(cs), "per_season": round(len(cs) / seasons_n, 1), "median": q(bids, 0.5), "p75": q(bids, 0.75), "p90": q(bids, 0.9), "max": max(bids),
               "teams_mean": round(statistics.mean(c["teams_bidding"] for c in cs), 2),
               "wins_at": {str(b): round(sum(1 for v in bids if v < b) / len(bids), 2) for b in (10, 15, 25, 38, 50, 63, 88, 125)},
               "share_left_median": q([c["share_left"] for c in cs if c.get("share_left") is not None], 0.5),
               "share_left_p75": q([c["share_left"] for c in cs if c.get("share_left") is not None], 0.75),
               "held": round(sum(1 for c in cs if c["n4_role"] >= 3) / len(cs), 2), "start2": round(sum(1 for c in cs if c["n4_start"] >= 2) / len(cs), 2),
               "ros_par_mean": round(statistics.mean(c["ros_par"] for c in cs), 1), "ros_par_median": q([c["ros_par"] for c in cs], 0.5),
               "spent": sum(bids), "dollars_per_par": round(sum(bids) / max(1.0, sum(c["ros_par"] for c in cs)), 2)}
        Cc[name] = row
        print(f"{name:28s} n {row['n']:3d} ({row['per_season']}/season) median ${row['median']} p75 ${row['p75']} p90 ${row['p90']} max ${row['max']} | teams {row['teams_mean']} | "
              f"wins at {row['wins_at']} | of FAAB left: median {row['share_left_median'] and round(row['share_left_median'], 2)} | held {row['held']} start2 {row['start2']} "
              f"| points over the cut, rest of season: mean {row['ros_par_mean']} | $ per point {row['dollars_per_par']}")
    res["C"] = Cc

    # ---------------- D. is our number slow on these rows?
    D = {}
    print("\nD. Our value against the points scored that week (players who played), league-wide free-agent proxy rows")
    allr = [x for x in P if x["fa"] and x["played"] and x["own"] is not None]
    for name in ("GO: top 3 + role/heir/big/snap/usage", "role: first starter's workload", "big game (10+ over the cut)", "heir: key teammate out, he's next",
                 "any sign today", "top 3, no reason"):
        rs = [x for x in allr if TRIG[name](C.signs(x, "fa_rank"))]
        if not rs:
            continue
        err = [x["actual"] - x["own"] for x in rs]
        errs = [x["actual"] - (x["sleeper"] or 0) for x in rs if x["sleeper"]]
        se = statistics.pstdev(err) / math.sqrt(len(err))
        D[name] = {"n": len(rs), "own": round(statistics.mean(x["own"] for x in rs), 2), "actual_mean": round(statistics.mean(x["actual"] for x in rs), 2),
                   "actual_median": round(statistics.median(x["actual"] for x in rs), 2),
                   "mean_minus_own": round(statistics.mean(err), 2), "z": round(statistics.mean(err) / se, 1),
                   "under_share": round(sum(1 for e in err if e < 0) / len(err), 3),
                   "sleeper": round(statistics.mean(x["sleeper"] for x in rs if x["sleeper"]), 2), "mean_minus_sleeper": round(statistics.mean(errs), 2),
                   "mae_own": round(statistics.mean(abs(e) for e in err), 2),
                   "mae_sleeper": round(statistics.mean(abs(x["actual"] - x["sleeper"]) for x in rs if x["sleeper"]), 2),
                   "mae_own_same": round(statistics.mean(abs(x["actual"] - x["own"]) for x in rs if x["sleeper"]), 2)}
        print(f"{name:40s}", D[name])
    res["D"] = D
    # ---------------- E. bid policy: bid B the first time a trigger fires on a real free agent
    E_ = {}
    print("\nE. Policy: bid $B the first week the trigger fires on a real free agent (this league 2023-26). A blind bid wins when it beats the winning bid, or nobody claimed him")
    for name in ("STARTER RB", "STARTER WR/TE", "heir, teammate on a reserve list", GO, "GO strict: top 3 + role/heir/big", "big game (10+ over the cut)"):
        ep = episodes(real, TRIG[name], "rk")
        ep = [x for x in ep if x["n4"] >= 1]
        rows_ = {}
        for B in (10, 15, 25, 38, 50, 63):
            won = [x for x in ep if (claim.get((x["s"], x["w"], x["sid"])) or {"bid": -1})["bid"] < B]
            par = sum(x["ros_par"] for x in won)
            rows_[B] = {"won": round(len(won) / len(ep), 2), "per_season": round(len(won) / seasons_n, 1),
                        "held": round(sum(map(HELD, won)) / max(1, len(won)), 2), "start2": round(sum(map(START2, won)) / max(1, len(won)), 2),
                        "ros_par_each": round(par / max(1, len(won)), 1), "dollars_per_point": round(B * len(won) / max(1.0, par), 2)}
        cl = [claim[(x["s"], x["w"], x["sid"])] for x in ep if (x["s"], x["w"], x["sid"]) in claim]
        E_[name] = {"episodes": len(ep), "per_season": round(len(ep) / seasons_n, 1), "claimed": round(len(cl) / len(ep), 2),
                    "bid_median": q([c["bid"] for c in cl], 0.5), "bid_p75": q([c["bid"] for c in cl], 0.75), "bid_p90": q([c["bid"] for c in cl], 0.9),
                    "teams3": round(sum(1 for c in cl if c["teams_bidding"] >= 3) / max(1, len(ep)), 2),
                    "held": round(sum(map(HELD, ep)) / len(ep), 2), "start2": round(sum(map(START2, ep)) / len(ep), 2),
                    "changer": round(sum(map(CHANGER, ep)) / len(ep), 2), "ros_par_each": round(statistics.mean(x["ros_par"] for x in ep), 1), "at": rows_}
        print(name, {k: v for k, v in E_[name].items() if k != "at"})
        for B, r in rows_.items():
            print("    $%d" % B, r)
    res["E"] = E_
    # what the league paid for its season changers, and what they did
    F = {}
    for name, g in (("undrafted, $30+", lambda c: c["bid"] >= BIG and c["drafted_round"] is None), ("undrafted, $50+", lambda c: c["bid"] >= MASSIVE and c["drafted_round"] is None),
                    ("every other paid claim", lambda c: 0 < c["bid"] < BIG)):
        cs = [c for c in R if g(c) and "own" in c]
        F[name] = {"n": len(cs), "bid_mean": round(statistics.mean(c["bid"] for c in cs), 1), "teams_mean": round(statistics.mean(c["teams_bidding"] for c in cs), 2),
                   "held": round(sum(1 for c in cs if c["n4_role"] >= 3) / len(cs), 2), "start2": round(sum(1 for c in cs if c["n4_start"] >= 2) / len(cs), 2),
                   "changer": round(sum(1 for c in cs if c["ros_start"] >= max(3, (c["ros_games"] + 1) // 2)) / len(cs), 2),
                   "ros_par_mean": round(statistics.mean(c["ros_par"] for c in cs), 1),
                   "dollars_per_point": round(sum(c["bid"] for c in cs) / sum(c["ros_par"] for c in cs), 2),
                   "by_pos": {p: sum(1 for c in cs if c["pos"] == p) for p in ("RB", "WR", "TE")},
                   "weeks_2_5": sum(1 for c in cs if (c["row_week"] or 0) <= 5), "n_games_1": sum(1 for c in cs if c["n_games"] <= 1)}
    res["F"] = F
    print("\nF. What the league paid and got:", json.dumps(F, indent=1))
    (C.OUT / "results.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
