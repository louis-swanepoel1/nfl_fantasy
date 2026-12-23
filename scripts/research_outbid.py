"""Who can outbid me (research; the rule it derives is wired off in bid_value.OUTBID_CAP).

Does a rival's FAAB left, and whether he could use the player, change what a bid must be to win?
This league's claims 2023-26, point-in-time, on research_rival_demand.py's harness (every team that
bid on a won claim, rosters and FAAB just before the run, bid_value.importance from each seat).

    python3 scripts/research_outbid.py register      # pre-registration (before any score)
    python3 scripts/research_outbid.py score [--seats FILE] [--boards DIR]

Offline: reads only the cache. Writes reports/registry/outbid_20261223.jsonl and .json.

The rule: bid = min(today's bid, 1 + the most FAAB left among rivals whose best lineup this week
gains G+ points with him). G is the constant derived (grid below; "all" = every rival, which can
never lose a claim today's bid wins: nobody can bid more than he has). With no such rival the bid is
min(today's bid, FLOOR_NONE).
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import pickle
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import protocol  # noqa: E402
import research_rival_demand as rrd  # noqa: E402

REG = ROOT / "reports" / "registry" / "outbid_20261223.jsonl"
OUT = ROOT / "reports" / "registry" / "outbid_20261223.json"
IDEA = "outbid_cap"
GRID = ("all", 0.01, 0.5, 1.0, 1.5, 2.0, 3.0, 5.0)     # G: lineup points a rival must gain to count
FLOOR_NONE = 1                                           # no rival counts: bid $1
PTS_PER_DOLLAR = 0.39                                    # reports/stage10_bid_ladder.md (0.38-0.42)
BANDS = ((1, 6), (7, 12), (13, 17))
SKILL = ("QB", "RB", "WR", "TE")


def band(w: int) -> str:
    return next(f"{a}-{b}" for a, b in BANDS if a <= w <= b)


def register() -> None:
    r = protocol.Registry(REG)
    r.register(IDEA, "nested_G",
               "bid = min(today's bid, 1 + max FAAB left among rivals gaining G+ lineup points this week with "
               f"him; none: ${FLOOR_NONE}). G from the grid {GRID}, nested by season (each of 2024-26 scored at "
               "the G its earlier seasons chose on surplus). Objective: surplus = won x (worth - bid) in the "
               "bidder's dollars against today's bid (control 0), every seat of a won claim, a tie loses; "
               "paired, SE clustered by season-week. Sound path: pooled, 2026 and changed-seat z >= -1. "
               "Beside it: claims won, FAAB on wins, points at 0.39 a dollar.", primary=True)
    for v, spec in (
        ("grid", "every G of the grid scored on all seasons (pooled optimum, bootstrap by season-week, plateau)"),
        ("all_rivals", "G = all: 1 + the richest rival's FAAB; lossless by construction, the floor of what "
                       "budgets alone can save"),
        ("cells", "G curve by week band (1-6, 7-12, 13-17) and class (QB/RB/WR/TE, K/DEF); a cell keeps its "
                  "own G only when its optimum differs from the pooled one by 2 SE of the difference"),
        ("second_richest", "G = all but the cap is 1 + the second-richest rival's FAAB (ignore one rich team)"),
        ("pos_need", "a rival counts only when the player would start for him this week (gain >= 0.5) AND he "
                     "has FAAB of $1+; same as G=0.5 with broke teams dropped (check of the floor)"),
        ("actual_bids", "the cap (G = all, and the nested G) applied to the bids teams really made: wins "
                        "lost, dollars saved"),
    ):
        r.register(IDEA, v, spec, primary=False)
    print(protocol.registry_table(REG))


# ---------------------------------------------------------------------------
def build_seats(cache: Path) -> list[dict]:
    orig = rrd._seat

    def seat(row, rid, bid, won, t, ro, pts, prev, sps, games, slots, left, mk, repl, top_rival, price, fb, g, act,
             season, w, old_max=None):
        s = orig(row, rid, bid, won, t, ro, pts, prev, sps, games, slots, left, mk, repl, top_rival, price, fb, g,
                 act, season, w, old_max)
        s["run"] = row["run"]
        s["note_budget"] = "budget" in (((t.get("metadata") or {}).get("notes")) or "").lower()
        s["left_all"] = {int(k): float(v) for k, v in left.items()}
        s["gain_all"] = {int(k): float(v) for k, v in g.items()}
        return s
    rrd._seat = seat
    c = rrd.Cache(cache)
    cfg = json.loads((ROOT / "config.json").read_text())
    sps = json.loads((cache / "sleeper_players.json").read_text())
    games = defaultdict(set)
    with open(cache / "games.csv") as fh:
        for gm in csv.DictReader(fh):
            games[(int(gm["season"]), int(gm["week"]))].update(
                {rrd.nflverse_team(gm["home_team"]), rrd.nflverse_team(gm["away_team"])})
    H = rrd.history(c, cfg["league_id"])
    seats = rrd.build(H, c, sps, games)["seats"]
    # check of the FAAB ledger: season totals against Sleeper's waiver_budget_used
    chk = {}
    for season, d in H.items():
        ros = c.v1(f"/league/{d['league']['league_id']}/rosters") or []
        spent = defaultdict(float)
        for w in range(1, 19):
            for t in d["tx"].get(w) or []:
                rrd._spend(t, spent)
        diffs = [abs(spent[r["roster_id"]] - float((r.get("settings") or {}).get("waiver_budget_used") or 0))
                 for r in ros]
        chk[season] = {"teams": len(ros), "exact": sum(x < 0.5 for x in diffs), "max_diff": max(diffs or [0]),
                       "adj": {r["roster_id"]: spent[r["roster_id"]] -
                               float((r.get("settings") or {}).get("waiver_budget_used") or 0) for r in ros}}
    return seats, chk


MODE = "A"            # A: the transaction ledger as it stands; B: Sleeper's season total applied from Week 1
ADJ: dict = {}        # season -> roster -> dollars Sleeper's waiver_budget_used differs from the ledger by
GRID_EXT = (8.0, 12.0, "nobody")     # added after the first score (the curve rose to the grid's edge)


def lefts(s: dict) -> dict:
    if MODE == "A":
        return s["left_all"]
    a = ADJ.get(s["season"]) or ADJ.get(str(s["season"])) or {}
    return {r: l + (a.get(r) or a.get(str(r)) or 0.0) for r, l in s["left_all"].items()}


def my_left(s: dict) -> float:
    return lefts(s).get(s["rid"], s["left"])


def cap_of(s: dict, G, kth: int = 1, need_cash: bool = False) -> int:
    """The most a rival who counts could bid, + 1 (FLOOR_NONE when nobody counts)."""
    if G == "nobody":
        return FLOOR_NONE
    ls = sorted((math.floor(max(0.0, l)) for r, l in lefts(s).items()
                 if r != s["rid"] and (G == "all" or s["gain_all"].get(r, 0.0) >= G)
                 and (not need_cash or l >= 1)), reverse=True)
    if len(ls) < kth:
        return FLOOR_NONE
    return ls[kth - 1] + 1


def capped(s: dict, G, **kw) -> int:
    return s["ours"] if s["ours"] < 1 else min(s["ours"], max(1, cap_of(s, G, **kw)))


def surplus(s: dict, b: int) -> float:
    return (s["worth"] - b) if rrd.wins(b, s) else 0.0


def paired(seats: list[dict], bid_fn) -> dict:
    """Surplus against today's bid, summed; SE clustered by season-week."""
    cl = defaultdict(float)
    out = {"seats": len(seats), "changed": 0, "wins_today": 0, "wins": 0, "faab_today": 0, "faab": 0}
    for s in seats:
        b = bid_fn(s)
        cl[(s["season"], s["week"])] += surplus(s, b) - surplus(s, s["ours"])
        out["changed"] += b != s["ours"]
        out["wins_today"] += rrd.wins(s["ours"], s)
        out["wins"] += rrd.wins(b, s)
        out["faab_today"] += s["ours"] if rrd.wins(s["ours"], s) else 0
        out["faab"] += b if rrd.wins(b, s) else 0
    xs = list(cl.values())
    n = len(xs)
    tot = sum(xs)
    m = tot / n if n else 0.0
    se = math.sqrt(sum((x - m) ** 2 for x in xs) * n / (n - 1)) if n > 1 else 0.0
    out.update({"surplus": round(tot, 1), "se": round(se, 1), "z": round(tot / se, 2) if se else None,
                "points": round(tot * PTS_PER_DOLLAR, 1), "clusters": n, "_cl": dict(cl)})
    return out


def pub(d: dict) -> dict:
    return {k: v for k, v in d.items() if k != "_cl"}


def best_G(seats):
    sc = {G: paired(seats, lambda s, G=G: capped(s, G))["surplus"] for G in GRID}
    return max(GRID, key=lambda G: (sc[G], -GRID.index(G))), sc


def boot(seats, n=2000, seed=11):
    rnd = random.Random(seed)
    per = {G: paired(seats, lambda s, G=G: capped(s, G))["_cl"] for G in GRID}
    keys = sorted(per[GRID[0]])
    picks = defaultdict(int)
    for _ in range(n):
        ks = [keys[rnd.randrange(len(keys))] for _ in keys]
        tot = {G: sum(per[G].get(k, 0.0) for k in ks) for G in GRID}
        picks[max(GRID, key=lambda G: (tot[G], -GRID.index(G)))] += 1
    return {str(G): round(picks[G] / n, 3) for G in GRID}


def facts(seats: list[dict]) -> dict:
    """Step 1: did the loser's budget cap his bid; is the winner's price set by a capped rival."""
    claims = defaultdict(list)
    for s in seats:
        claims[(s["season"], s["week"], s["run"], s["pid"])].append(s)

    def cell(cs):
        o = defaultdict(int)
        for ss in cs:
            win = next((s for s in ss if s["won"]), None)
            if win is None:
                continue
            o["won_claims"] += 1
            rich = max((math.floor(max(0.0, l)) for r, l in lefts(win).items() if r != win["rid"]), default=0)
            o["paid"] += win["bid"]
            if win["bid"] > rich + 1:
                o["paid_over_any_rival_could"] += 1
                o["dollars_over_any_rival_could"] += win["bid"] - (rich + 1)
            o["rivals_able_to_top_winner"] += sum(1 for r, l in lefts(win).items()
                                                  if r != win["rid"] and math.floor(max(0.0, l)) >= win["bid"])
            o["nobody_could_top"] += rich < win["bid"]
            losers = [s for s in ss if not s["won"]]
            if not losers:
                continue
            o["contested"] += 1
            o["losers"] += len(losers)
            o["ledger_below_bid"] += sum(1 for s in ss if my_left(s) < s["bid"])      # the ledger is wrong here
            capd = [s for s in losers if s["bid"] >= math.floor(max(0.0, my_left(s)))]
            o["losers_at_budget"] += len(capd)
            o["losers_at_budget_broke"] += sum(1 for s in capd if my_left(s) < 1)
            o["losers_within_10pct"] += sum(1 for s in losers if my_left(s) >= 1 and s["bid"] >= 0.9 * my_left(s))
            o["losers_over_budget_note"] += sum(1 for s in losers if s.get("note_budget"))
            # a loser worth (by our rule) more than the winner paid, but without the money
            o["losers_worth_more_but_short"] += sum(1 for s in losers if s["worth"] >= win["bid"] and
                                                    math.floor(max(0.0, my_left(s))) < win["bid"])
            top = max(losers, key=lambda s: s["bid"])
            o["runner_up_at_budget"] += top["bid"] >= math.floor(max(0.0, my_left(top)))
            o["runner_up_at_budget_with_money"] += (top["bid"] >= math.floor(max(0.0, my_left(top)))) and my_left(top) >= 1
            o["over_runner_up_plus_1"] += max(0, win["bid"] - top["bid"] - 1)
        return dict(o)
    cs = list(claims.values())
    out = {"all": cell(cs)}
    for a, b in BANDS:
        out[f"weeks {a}-{b}"] = cell([ss for ss in cs if a <= ss[0]["week"] <= b])
    out["skill"] = cell([ss for ss in cs if ss[0]["pos"] in SKILL])
    out["kdef"] = cell([ss for ss in cs if ss[0]["pos"] not in SKILL])
    for y in sorted({s["season"] for s in seats}):
        out[str(y)] = cell([ss for ss in cs if ss[0]["season"] == y])
    # budgets by band: median FAAB left, teams under $5
    for a, b in BANDS:
        ls = [l for ss in cs if a <= ss[0]["week"] <= b for l in lefts(ss[0]).values()]
        ls.sort()
        out[f"weeks {a}-{b}"].update({"median_left": ls[len(ls) // 2] if ls else None,
                                      "share_under_5": round(sum(l < 5 for l in ls) / len(ls), 3) if ls else None})
    return out


def display(seats: list[dict], G) -> dict:
    """Step 3: would "Only N teams can bid over $X" change a bid by $3+?"""
    def cell(ss):
        live = [s for s in ss if s["ours"] >= 1]
        o = {"bids": len(live)}
        for name, g in (("all", "all"), ("derived", G)):
            d = [s["ours"] - capped(s, g) for s in live]
            o[name] = {"changed": sum(x > 0 for x in d), "by_3_plus": sum(x >= 3 for x in d),
                       "lost": sum(rrd.wins(s["ours"], s) and not rrd.wins(capped(s, g), s) for s in live)}
        can = sorted(sum(1 for r, l in lefts(s).items() if r != s["rid"] and math.floor(max(0.0, l)) >= s["ours"])
                     for s in live)
        o["rivals_who_can_top"] = {"min": can[0], "p10": can[len(can) // 10], "median": can[len(can) // 2]} if can else None
        o["two_or_fewer_can_top"] = sum(x <= 2 for x in can)
        o["five_or_fewer_can_top"] = sum(x <= 5 for x in can)
        mg = sorted(max(math.floor(max(0.0, l)) for r, l in lefts(s).items() if r != s["rid"]) - s["ours"] for s in live)
        o["richest_rival_minus_bid"] = {"min": mg[0], "under_50": sum(x < 50 for x in mg), "median": mg[len(mg) // 2]} if mg else None
        return o
    out = {"all": cell(seats)}
    for a, b in BANDS:
        out[f"weeks {a}-{b}"] = cell([s for s in seats if a <= s["week"] <= b])
    return out


def live_boards(d: Path) -> dict | None:
    if not d.exists():
        return None
    rows, n = [], 0
    for f in sorted(d.glob("*.json")):
        try:
            b = json.loads(f.read_text())
        except ValueError:
            continue
        w = b.get("waivers") or {}
        lg = w.get("league") or []
        if not lg:
            continue
        n += 1
        rich = max((math.floor(max(0.0, x.get("faab_left") or 0)) for x in lg if not x.get("me")), default=0)
        bids = [(t.get("name"), (t.get("bid") or {}).get("suggested") if isinstance(t.get("bid"), dict) else t.get("bid"))
                for t in (w.get("targets") or [])]
        for step in ((w.get("plan") or {}).get("steps") or []):
            if isinstance(step, dict) and step.get("bid") is not None:
                bids.append((step.get("add") or step.get("name"), step.get("bid")))
        bids = [((n or {}).get("name") if isinstance(n, dict) else n, b_) for n, b_ in bids]
        for name, bid in bids:
            if isinstance(bid, (int, float)) and bid >= 1:
                rows.append({"board": f.stem, "week": b.get("week"), "name": name, "bid": bid, "richest_rival": rich,
                             "capped": min(bid, rich + 1)})
    return {"boards": n, "bids": len(rows), "changed": sum(r["capped"] < r["bid"] for r in rows),
            "by_3_plus": sum(r["bid"] - r["capped"] >= 3 for r in rows),
            "boards_by_3_plus": len({r["board"] for r in rows if r["bid"] - r["capped"] >= 3}), "rows": rows[:40]}


def score(a) -> None:
    r = protocol.Registry(REG)
    if r.primary(IDEA) is None:
        raise SystemExit("register first")
    sp = Path(a.seats)
    if sp.exists():
        seats, chk = pickle.loads(sp.read_bytes())
    else:
        seats, chk = build_seats(Path(a.cache))
        sp.write_bytes(pickle.dumps((seats, chk)))
    global MODE
    MODE = a.mode
    ADJ.update({y: v.get("adj") or {} for y, v in chk.items()})
    if "grid_extended" not in {v for (_, v) in r._reg}:
        r.register(IDEA, "grid_extended", f"added after the first score, which rose to the grid's edge (protocol 3): G "
                   f"extended with {GRID_EXT} ('nobody' = bid $1 whenever today's bid is $1+), each row split "
                   "into caps set by a budget and caps where no rival counts", primary=False)
    seasons = sorted({s["season"] for s in seats})
    out = {"mode": MODE, "seasons": seasons, "seats": len(seats), "faab_ledger_check": chk, "facts": facts(seats)}
    # control
    ctl = paired(seats, lambda s: s["ours"])
    assert ctl["surplus"] == 0 and ctl["changed"] == 0
    # grid
    grid = {}
    for G in GRID:
        d = paired(seats, lambda s, G=G: capped(s, G))
        d["by_season"] = {y: pub(paired([s for s in seats if s["season"] == y], lambda s, G=G: capped(s, G)))
                          for y in seasons}
        d["changed_contested"] = pub(paired([s for s in seats if s["contested"] and capped(s, G) != s["ours"]],
                                            lambda s, G=G: capped(s, G)))
        grid[str(G)] = pub(d)
    gbest, sc = best_G(seats)
    top = grid[str(gbest)]
    plateau = [G for G in GRID if sc[G] >= sc[gbest] - top["se"]]
    out["grid"] = {"rows": grid, "pooled_best": gbest, "bootstrap_pick_share": boot(seats),
                   "plateau_within_1se": plateau, "plateau_centre": plateau[len(plateau) // 2]}
    r.record(IDEA, "grid", {"pooled_best": gbest, "surplus": {str(G): sc[G] for G in GRID},
                            "boot": out["grid"]["bootstrap_pick_share"], "plateau": plateau})
    # nested
    picks, rows = {}, []
    for y in seasons[1:]:
        g, _ = best_G([s for s in seats if s["season"] < y])
        picks[y] = g
        rows += [(s, g) for s in seats if s["season"] == y]
    gmap = {id(s): g for s, g in rows}
    ns = [s for s, _ in rows]
    fn = lambda s: capped(s, gmap[id(s)])  # noqa: E731
    nested = paired(ns, fn)
    per = {y: pub(paired([s for s in ns if s["season"] == y], fn)) for y in seasons[1:]}
    chg = pub(paired([s for s in ns if fn(s) != s["ours"]], fn))
    chg_c = pub(paired([s for s in ns if s["contested"] and fn(s) != s["ours"]], fn))
    g2026, _ = best_G([s for s in seats if s["season"] < seasons[-1]])
    zs = [nested["z"], per[seasons[-1]]["z"], chg_c["z"]]
    sound = all(z is None or z >= -1 for z in zs)
    out["nested"] = {"picks": picks, "pooled": pub(nested), "by_season": per, "changed": chg, "changed_contested": chg_c,
                     "proposed_G": g2026, "sound_path": sound}
    r.record(IDEA, "nested_G", {"summary": f"picks {picks}; surplus {nested['surplus']} +- {nested['se']} "
                                f"(z {nested['z']}); 2026 z {per[seasons[-1]]['z']}; changed contested z "
                                f"{chg_c['z']}; wins {nested['wins']} v {nested['wins_today']}; FAAB "
                                f"{nested['faab']} v {nested['faab_today']}; sound {sound}"})
    # all rivals
    r.record(IDEA, "all_rivals", {k: grid["all"][k] for k in ("changed", "wins", "wins_today", "faab", "faab_today",
                                                              "surplus", "se", "z")})
    # cells
    cells = {}
    for name, flt in ([(f"weeks {a}-{b}", (lambda s, a=a, b=b: a <= s["week"] <= b)) for a, b in BANDS] +
                      [("skill", lambda s: s["pos"] in SKILL), ("kdef", lambda s: s["pos"] not in SKILL),
                       ("contested", lambda s: s["contested"]), ("uncontested", lambda s: not s["contested"])]):
        ss = [s for s in seats if flt(s)]
        gb, scc = best_G(ss)
        d_best = paired(ss, lambda s, gb=gb: capped(s, gb))
        d_pool = paired(ss, lambda s: capped(s, gbest))
        diff = defaultdict(float)
        for k, v in d_best["_cl"].items():
            diff[k] += v
        for k, v in d_pool["_cl"].items():
            diff[k] -= v
        xs = list(diff.values())
        n = len(xs)
        m = sum(xs) / n if n else 0
        se = math.sqrt(sum((x - m) ** 2 for x in xs) * n / (n - 1)) if n > 1 else 0
        cells[name] = {"seats": len(ss), "team_seasons_ok": len(ss) >= 300, "best_G": gb,
                       "curve": {str(G): scc[G] for G in GRID},
                       "at_pooled_G": pub(d_pool), "own_minus_pooled": round(sum(xs), 1), "se_diff": round(se, 1),
                       "differs_2se": bool(se and abs(sum(xs)) > 2 * se)}
    out["cells"] = cells
    r.record(IDEA, "cells", {k: {"best_G": v["best_G"], "own_minus_pooled": v["own_minus_pooled"],
                                 "se_diff": v["se_diff"], "differs_2se": v["differs_2se"]} for k, v in cells.items()})
    ext = {}
    for G in GRID + GRID_EXT:
        d = paired(seats, lambda s, G=G: capped(s, G))
        ch = [s for s in seats if capped(s, G) != s["ours"]]
        ext[str(G)] = {"surplus": d["surplus"], "se": d["se"], "z": d["z"], "wins": d["wins"], "faab": d["faab"],
                       "changed": len(ch),
                       "changed_by_budget": sum(1 for s in ch if cap_of(s, G) > FLOOR_NONE),
                       "changed_nobody_counts": sum(1 for s in ch if cap_of(s, G) <= FLOOR_NONE),
                       "changed_contested": sum(1 for s in ch if s["contested"]),
                       "wins_lost": sum(1 for s in ch if rrd.wins(s["ours"], s) and not rrd.wins(capped(s, G), s)),
                       "contested": pub(paired([s for s in seats if s["contested"]], lambda s, G=G: capped(s, G))),
                       "uncontested": pub(paired([s for s in seats if not s["contested"]], lambda s, G=G: capped(s, G)))}
    out["grid_extended"] = ext
    r.record(IDEA, "grid_extended", {k: {x: v[x] for x in ("surplus", "z", "wins", "changed_by_budget")}
                                     for k, v in ext.items()})
    d2 = pub(paired(seats, lambda s: capped(s, "all", kth=2)))
    out["second_richest"] = d2
    r.record(IDEA, "second_richest", d2)
    d3 = pub(paired(seats, lambda s: capped(s, 0.5, need_cash=True)))
    out["pos_need"] = d3
    r.record(IDEA, "pos_need", d3)
    # actual bids
    act = {}
    for name, g in (("all", "all"), ("derived", g2026)):
        o = defaultdict(int)
        for s in seats:
            if not s["won"] or s["bid"] < 1:
                continue
            b = min(s["bid"], max(1, cap_of(s, g)))
            o["wins"] += 1
            o["changed"] += b < s["bid"]
            if b < s["bid"] and s["top_rival"] is not None and b <= s["top_rival"]:
                o["lost"] += 1
            else:
                o["saved"] += s["bid"] - b
        act[name] = dict(o)
    out["actual_bids"] = act
    r.record(IDEA, "actual_bids", act)
    out["display"] = display(seats, g2026)
    out["live_boards"] = live_boards(Path(a.boards)) if a.boards else None
    (OUT if MODE == "A" else OUT.with_name(OUT.stem + "_ledgerB.json")).write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("register", "score"))
    ap.add_argument("--cache", default=str(ROOT / ".cache"))
    ap.add_argument("--seats", default="/tmp/outbid_seats.pkl")
    ap.add_argument("--boards", default="")
    ap.add_argument("--mode", default="A", choices=("A", "B"))
    a = ap.parse_args()
    register() if a.cmd == "register" else score(a)


if __name__ == "__main__":
    main()
