"""Derivation job 8, task 1: the stakes bars and the claim-shape bars (see register.py; research only, numpy).

    python3 scripts/dev/smallbars/stakes_claims.py world   <pad>            # the replay inputs load (48 team-seasons)
    python3 scripts/dev/smallbars/stakes_claims.py prune   <pad> [--record] # prune_week: MIN_HELP, the 3-point swing
    python3 scripts/dev/smallbars/stakes_claims.py later   <pad> [--record] # later_value: LATER_MIN / LATER_ROS_MIN
    python3 scripts/dev/smallbars/stakes_claims.py claims  <pad> [--record] # claim_shape: NEIGHBOURS, chain, fallback
    python3 scripts/dev/smallbars/stakes_claims.py skip    <pad> --record   # bid_class: measured in R2, recorded skipped

<pad> holds cache/ (the shared .cache plus the 2023-25 league matchups), stage6/cuts_*.npz, stage10/seats.json and
stage5/kdef_rows.json (pad.sh builds it). Every table goes to <pad>/out/<idea>.json. Nothing live is read or changed.
Today's value is the control: its column scores exactly 0 (asserted). No arm refits a model: seed count 0.
"""
from __future__ import annotations

import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "r2"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "addbar"))

import score as A  # noqa: E402  (the add-bar world)
import derive as D  # noqa: E402  (cluster sums, plateau, bootstrap)
import protocol  # noqa: E402
import research_rival_demand as R  # noqa: E402
import stakes  # noqa: E402
import waivers as WV  # noqa: E402
from sources import nflverse_team  # noqa: E402

REG = ROOT / "reports" / "registry" / "derive_small_bars_20261229.jsonl"
SEASONS = [2023, 2024, 2025, 2026]
REG_WEEKS = range(2, 15)                 # regular season, Weeks 2-14
FAAB = WV.FAAB_POINT                     # 0.39 lineup points a dollar
STREAM_BAR = WV.DERIVED_R2_VALUES["STREAM_GAIN"]     # the live stream bar (1.875, on since 23 Dec 2026)
CLAIM_MIN = WV.MIN_GAIN                  # a claim from 0.5 (owner, 23 Dec 2026)
STREAM_DOLLARS = {"K": 1.0, "DEF": 2.0}  # median uncontested winning bid (research_rival_demand)
MED_F = stakes.MEDIAN_SD_FACTOR
SHRINK = 3.0                             # weeks of prior in a team's non-skill points (a replay device, not a bar)
RNG = np.random.default_rng(29)


def phi(x):
    return math.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)


def Phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def train(s):
    """The seasons a value for season s may be read from: the ones before it; 2023 has none, so the other three
    (leave one season out, said in the report)."""
    return [t for t in SEASONS if t < s] or [t for t in SEASONS if t != s]


# ------------------------------------------------------------------ inputs
def setup(pad: Path):
    cache = pad / "cache"
    skill, plays, rost, seats = A.load(cache, pad)
    W = A.World(skill, plays, rost, seats)
    cfg = json.loads((ROOT / "config.json").read_text())
    H = R.history(R.Cache(cache), str(cfg["league_id"]))
    return W, H


def kdef(pad: Path):
    by = defaultdict(dict)
    for r in json.loads((pad / "stage5" / "kdef_rows.json").read_text()):
        ent = r["team"] if r["pos"] == "DEF" else r["id"]
        if ent and r["pred"] is not None and r["played"] and r["actual"] is not None:
            by[(r["s"], r["w"], r["pos"])][ent] = r
    return by


def ents(ids):
    return {(nflverse_team(p) if p.isalpha() else p) for p in ids}


def team_weeks(W, H):
    """(s, w, rid) -> the team-week: points scored, opponent, the roster it came in with, the projected total."""
    T = {}
    for s in SEASONS:
        for w, mus in H[s]["matchups"].items():
            ro = W.rost.get((s, w - 1))
            if not ro or w > A.last_week(s):
                continue
            mid = defaultdict(list)
            for m in mus:
                if m.get("matchup_id"):
                    mid[m["matchup_id"]].append(m["roster_id"])
            for m in mus:
                rid = m["roster_id"]
                if rid not in ro:
                    continue
                opp = [x for x in mid.get(m.get("matchup_id"), []) if x != rid]
                roster = frozenset(ro[rid])
                V, Ac, _, n = W.actual(s, w, roster)
                T[(s, w, rid)] = {"pts": float(m.get("points") or 0.0), "opp": opp[0] if len(opp) == 1 else None,
                                  "roster": roster, "V": V, "A": Ac, "n": n}
    # projected total = the skill lineup's projection + the team's own non-skill points so far (shrunk to a prior)
    rest = {k: t["pts"] - t["A"] for k, t in T.items()}
    prior = {s: float(np.mean([v for (ss, _, _), v in rest.items() if ss in train(s)])) for s in SEASONS}
    for (s, w, rid), t in T.items():
        e = [rest[(s, v, rid)] for v in range(2, w) if (s, v, rid) in rest]
        t["proj"] = t["V"] + (sum(e) + SHRINK * prior[s]) / (len(e) + SHRINK)
    sd_m, sd_t = {}, {}
    for s in SEASONS:
        rm = [(t["pts"] - T[(ss, w, t["opp"])]["pts"]) - (t["proj"] - T[(ss, w, t["opp"])]["proj"])
              for (ss, w, rid), t in T.items() if ss in train(s) and t["opp"] and (ss, w, t["opp"]) in T]
        sd_m[s] = float(np.std(rm))
        sd_t[s] = float(np.std([t["pts"] - t["proj"] for (ss, _, _), t in T.items() if ss in train(s)]))
    for (s, w, rid), t in T.items():
        o = T.get((s, w, t["opp"])) if t["opp"] else None
        others = [u for (ss, ww, r2), u in T.items() if ss == s and ww == w and r2 != rid]
        t["others"] = sorted((u["pts"] for u in others), reverse=True)
        if o is None or len(others) < 11:
            t["slope"] = None
            continue
        t["opp_pts"] = o["pts"]
        t["win_prob"] = Phi((t["proj"] - o["proj"]) / sd_m[s])
        sm = sd_t[s] * MED_F
        zm = (t["proj"] - statistics.median(u["proj"] for u in others)) / sm
        t["med_prob"] = Phi(zm)
        # stakes.week_help: pts x (slope(win_prob, sd) + median_slope), the same normal approximation
        t["slope"] = phi((t["proj"] - o["proj"]) / sd_m[s]) / sd_m[s] + phi(zm) / sm
    # that season's earlier-weeks mean win points per point (Week 2: the training seasons' mean)
    allsl = defaultdict(list)
    for (s, w, rid), t in T.items():
        if t.get("slope") is not None:
            allsl[(s, w)].append(t["slope"])
    ppp = {}
    for s in SEASONS:
        base = float(np.mean([x for (ss, _), v in allsl.items() if ss in train(s) for x in v]))
        for w in range(2, 18):
            e = [x for v in range(2, w) for x in allsl.get((s, v), [])]
            ppp[(s, w)] = float(np.mean(e)) if e else base
    return T, ppp, sd_m, sd_t


def result(my, opp, others):
    """Win points of a week: the matchup, plus the median game (top 6 of 12)."""
    a = 1.0 if my > opp else 0.5 if my == opp else 0.0
    cut = others[5]
    return a + (1.0 if my > cut else 0.5 if my == cut else 0.0)


def later_real(W, s, w, a, b, weighted=False):
    """Scored lineup points of roster a less roster b over the weeks after w (lineup re-picked each week)."""
    return float(sum((A.wt(k) if weighted else 1.0) * (W.actual(s, k, a)[1] - W.actual(s, k, b)[1])
                     for k in range(w + 1, A.last_week(s) + 1)))


def repl_later(W, s, w, roster, d, held):
    """The drop's later scored lineup points over a replacement: each later week his place holds the 4th-best free
    agent at his position by that week's projection (waivers.REPL_RANK, as DropCost floors a slot)."""
    pos = next((W.skill[(s, k)][d][2] for k in range(w, 0, -1) if d in W.skill.get((s, k), {})), None)
    tot = 0.0
    for k in range(w + 1, A.last_week(s) + 1):
        pool = W.skill.get((s, k), {})
        free = sorted((i for i, e in pool.items() if e[2] == pos and i not in held), key=lambda i: (-pool[i][0], i))
        alt = (roster - {d}) | ({free[WV.REPL_RANK - 1]} if len(free) >= WV.REPL_RANK else set())
        tot += W.actual(s, k, roster)[1] - W.actual(s, k, alt)[1]
    return float(tot)


def week_moves(W, T, by, s, w, rid, held, kdef_held, cost="frozen"):
    """The this-week moves a team-week can form: (kind, projected gain, scored gain, cost in points, later proj)."""
    t = T[(s, w, rid)]
    roster = t["roster"]
    out, avail = [], []
    d, cands = (None, [])
    if t["n"] >= 6:
        d, cands = W.evaluate(s, w, roster, held)
    drop_later = 0.0
    if d is not None and cost == "frozen":
        drop_later = later_real(W, s, w, roster, roster - {d})
    elif d is not None and cost == "repl":
        drop_later = repl_later(W, s, w, roster, d, held)
    mine_e = ents(roster)
    for pos in ("K", "DEF"):
        pool = by.get((s, w, pos), {})
        mine = [e for e in mine_e if e in pool]
        free = sorted((e for e in pool if e not in kdef_held), key=lambda e: (-pool[e]["pred"], e))
        if not mine or not free:
            continue                                   # a hole is a need, not a this-week-only move
        inc = max(mine, key=lambda e: (pool[e]["pred"], e))
        c = free[0]
        g, r = pool[c]["pred"] - pool[inc]["pred"], pool[c]["actual"] - pool[inc]["actual"]
        avail.append((g, r))
        if g >= STREAM_BAR:
            out.append((pos, g, r, STREAM_DOLLARS[pos] * FAAB + drop_later, 0.0))
    best = None
    for c in cands:
        if c["g_now"] <= 0:
            continue
        later = c["pts"] - A.wt(w) * c["g_now"]
        if best is None or c["g_now"] > best[0]["g_now"]:
            best = (c, later)
    if best is not None:
        c, later = best
        new = (roster - {d}) | {c["id"]}
        r_now = W.actual(s, w, new)[1] - W.actual(s, w, roster)[1]
        avail.append((c["g_now"], r_now))
    two = [(c, c["pts"] - A.wt(w) * c["g_now"]) for c in cands if c["g_now"] >= CLAIM_MIN
           and c["pts"] - A.wt(w) * c["g_now"] < stakes.LATER_MIN]
    if two:
        c, later = max(two, key=lambda x: (x[0]["g_now"], x[0]["id"]))
        bid = W.bid(c["cls"], c["pts"] if c["cls"] == "later" else c["g_now"])
        rp = W.rival_price(s, w, c["id"], rid)
        if rp is None or bid > rp:
            new = (roster - {d}) | {c["id"]}
            r_now = W.actual(s, w, new)[1] - W.actual(s, w, roster)[1]
            out.append(("skill", c["g_now"], r_now, bid * FAAB - (0.0 if cost == "bid" else later_real(W, s, w, new, roster)), later))
    return out, avail


# ------------------------------------------------------------------ the three readings and the verdict
def comp(d, cl):
    """A paired comparison in protocol's shape: mean a cluster, its SE, z, clusters."""
    x = D.csum(np.asarray(d, float).reshape(-1, 1), cl)[:, 0] if len(d) else np.zeros(0)
    n = len(x)
    if n == 0:
        return {"gain": 0.0, "se": None, "z": None, "n": 0}
    g = float(x.mean())
    se = float(x.std(ddof=1) / math.sqrt(n)) if n > 1 else None
    z = None if se is None else (0.0 if se == 0 and g == 0 else (g / se if se > 0 else None))
    return {"gain": round(g, 5), "se": None if se is None else round(se, 5), "z": None if z is None else round(z, 2),
            "n": n}


def readings(M, cl, season, grid, today, kept=None, labels=None, sound=None, entry=None, all_cl=None):
    """M: units x grid of the objective (higher is better); cl: team-season of each unit; kept: units x grid of the
    decision itself (targeted rows = units where the proposed value decides differently from today's).
    all_cl: every team-season of the frame (so a team-season with no decision counts as 0)."""
    M = np.asarray(M, float)
    cl, season = np.asarray(cl), np.asarray(season)
    grid = list(grid)
    ti = grid.index(today)
    assert float(np.abs(M[:, ti] - M[:, ti]).sum()) == 0.0
    Dm = M - M[:, [ti]]                                  # against the control: its column is exactly 0
    assert float(np.abs(Dm[:, ti]).max() if len(Dm) else 0.0) == 0.0
    print(f"control ({today}) scores exactly {float(Dm[:, ti].sum()):.1f} over {len(M)} units")
    CS = D.csum(Dm, cl)
    if all_cl is not None:
        CS = np.vstack([CS, np.zeros((len(set(all_cl)) - len(CS), len(grid)))])
    centre, opt, ok = D.plateau(CS, np.asarray(range(len(grid))))
    bs = D.boot_argmax(CS, np.arange(len(grid)), centre, RNG).astype(int)
    lab = labels or [str(g) for g in grid]
    picks, nested = {}, np.zeros(len(M))
    for S in SEASONS:
        tr = np.isin(season, train(S))
        c = D.plateau(D.csum(Dm[tr], cl[tr]), np.arange(len(grid)))[0] if tr.sum() else ti
        picks[S] = lab[c]
        nested[season == S] = Dm[season == S, c]
    pi = lab.index(picks[SEASONS[-1]])                   # the value 2023-25 pick: proposed for 2026
    d = Dm[:, pi]
    n_ts = len(CS)
    scale = float(np.abs(D.csum(M[:, [ti]], cl)).mean()) if len(M) else 0.0
    per = {}
    for S in SEASONS:
        k = season == S
        x = comp(d[k], cl[k])
        if all_cl is not None:                           # team-seasons without a decision count as 0
            nS = len({c for c in all_cl if int(str(c).split("-")[0]) == S})
            v = np.concatenate([D.csum(d[k].reshape(-1, 1), cl[k])[:, 0] if k.sum() else np.zeros(0),
                                np.zeros(max(0, nS - x["n"]))])
            g, se = float(v.mean()), float(v.std(ddof=1) / math.sqrt(len(v)))
            x = {"gain": round(g, 5), "se": round(se, 5), "n": len(v),
                 "z": round(g / se, 2) if se > 0 else (0.0 if g == 0 else None)}
        x["mae_a"], x["mae_b"] = round(scale, 5), round(scale - x["gain"], 5)
        per[S] = x
    changed = (np.asarray(kept)[:, pi] != np.asarray(kept)[:, ti]) if kept is not None else np.abs(d) > 1e-12
    tg = comp(d[changed], cl[changed])
    tot = CS.sum(0)
    se_tot = np.sqrt(n_ts / (n_ts - 1) * ((CS - CS.mean(0)) ** 2).sum(0))
    curve = [{"g": lab[i], "per_ts": round(float(tot[i] / n_ts), 5), "se": round(float(se_tot[i] / n_ts), 5),
              "z": round(float(tot[i] / se_tot[i]), 2) if se_tot[i] > 0 else 0.0,
              "kept": None if kept is None else int(np.asarray(kept)[:, i].sum())} for i in range(len(grid))]
    out = {"units": int(len(M)), "team_seasons_frame": n_ts, "team_seasons_with_decision": int(len(set(cl.tolist()))),
           "today": lab[ti], "nested_picks": picks, "nested_walk": comp(nested, cl),
           "pooled_opt": lab[opt], "boot68": [lab[int(np.percentile(bs, 16))], lab[int(np.percentile(bs, 84))]],
           "boot95": [lab[int(np.percentile(bs, 2.5))], lab[int(np.percentile(bs, 97.5))]],
           "today_in_boot95": bool(np.percentile(bs, 2.5) <= ti <= np.percentile(bs, 97.5)),
           "plateau_centre": lab[centre], "plateau": [lab[ok[0]], lab[ok[-1]]],
           "edge": {"lo": bool(ok[0] == 0), "hi": bool(ok[-1] == len(grid) - 1)},
           "proposed": lab[pi], "same_as_today": bool(pi == ti), "per_season": per, "targeted": tg,
           "targeted_units": int(changed.sum()), "curve": curve, "seeds": 0}
    if pi != ti:
        v = protocol.verdict(per, subset=tg, sound=sound, current=2026, seasons=tuple(SEASONS), registry_entry=entry)
        out["verdict"] = {k: v.get(k) for k in ("adopt", "path", "verdict", "guard", "season_guard", "season_block",
                                                "pooled", "reasons", "expected_realised", "realised_factor",
                                                "registry")}
        out["season_lines"] = protocol.season_line(per)
    else:
        out["verdict"] = {"adopt": False, "verdict": "same as today: nothing to adopt"}
        out["season_lines"] = protocol.season_line(per)
    return out


def show(name, r):
    print(f"\n== {name}: units {r['units']}, team-seasons with the decision {r['team_seasons_with_decision']} of "
          f"{r['team_seasons_frame']}; seeds {r['seeds']}")
    print(f"today {r['today']} | nested picks {r['nested_picks']} (walk-forward {r['nested_walk']}) | pooled optimum "
          f"{r['pooled_opt']} boot68 {r['boot68']} boot95 {r['boot95']} | plateau centre {r['plateau_centre']} "
          f"{r['plateau']} edge {r['edge']}")
    print("curve (per team-season against today's): " + "; ".join(
        f"{c['g']}: {c['per_ts']:+.4f} (z {c['z']}, kept {c['kept']})" for c in r["curve"]))
    print(f"proposed {r['proposed']} vs today: per season " + "; ".join(
        f"{s}: {x['gain']:+.4f} z {x['z']} n {x['n']}" for s, x in r["per_season"].items())
        + f" | targeted {r['targeted']} ({r['targeted_units']} units)")
    print("verdict:", json.dumps(r["verdict"]))
    print("season lines:", r["season_lines"])


def write(pad, name, obj):
    (pad / "out").mkdir(exist_ok=True)
    (pad / "out" / f"{name}.json").write_text(json.dumps(obj, indent=1, default=str))


# ------------------------------------------------------------------ prune_week
VARIANT = {"frozen": "min_help_nested", "repl": "min_help_repl_drop", "bid": "min_help_bid_only"}


def prune(pad: Path, rec: bool, cost="frozen"):
    variant = VARIANT[cost]
    W, H = setup(pad)
    by = kdef(pad)
    T, ppp, sd_m, sd_t = team_weeks(W, H)
    grid = [0.0, 0.001, 0.0025, 0.005, 0.0075, 0.01, 0.015, 0.02, 0.03, 0.05, 0.075, 0.1, 0.15, 0.2, 0.3, 9.0]
    labels = [str(g) for g in grid[:-1]] + ["never"]
    rows, meta, kept, moves_all, avail_all = [], [], [], [], []
    all_cl = set()
    for s in SEASONS:
        for w in REG_WEEKS:
            ro = W.rost.get((s, w - 1))
            if not ro:
                continue
            held = set().union(*ro.values())
            kh = ents(held)
            for rid in sorted(ro):
                t = T.get((s, w, rid))
                if t is None or t.get("slope") is None:
                    continue
                all_cl.add(f"{s}-{rid}")
                mv, avail = week_moves(W, T, by, s, w, rid, held, kh, cost)
                base = result(t["pts"], t["opp_pts"], t["others"])
                if avail:
                    g, r = max(avail)
                    avail_all.append((s, w, rid, g, r, result(t["pts"] + r, t["opp_pts"], t["others"]) - base,
                                      t["slope"]))
                if not mv:
                    continue
                m_row, k_row = [], []
                for h in grid:
                    on = [m for m in mv if abs(m[1] * t["slope"]) >= h - 1e-12]
                    flip = result(t["pts"] + sum(m[2] for m in on), t["opp_pts"], t["others"]) - base
                    m_row.append(flip - ppp[(s, w)] * sum(m[3] for m in on))
                    k_row.append(len(on))
                rows.append(m_row)
                kept.append(k_row)
                meta.append((s, f"{s}-{rid}"))
                for m in mv:
                    moves_all.append({"s": s, "w": w, "rid": rid, "kind": m[0], "proj": m[1], "real": m[2],
                                      "cost": m[3], "help": m[1] * t["slope"],
                                      "flip": result(t["pts"] + m[2], t["opp_pts"], t["others"]) - base})
    M = np.array(rows)
    season = np.array([m[0] for m in meta])
    cl = np.array([m[1] for m in meta])
    print(f"margin SD by season (fitted on the seasons before; 2023 on the other three): "
          f"{ {s: round(v, 1) for s, v in sd_m.items()} }; team SD { {s: round(v, 1) for s, v in sd_t.items()} }")
    print(f"this-week-only moves formed: {len(moves_all)} "
          f"({ {k: sum(1 for m in moves_all if m['kind'] == k) for k in ('K', 'DEF', 'skill')} }) in {len(M)} team-weeks")
    reg = protocol.Registry(REG)
    r = readings(M, cl, season, grid, 0.005, kept=kept, labels=labels, all_cl=sorted(all_cl),
                 sound="a this-week-only move is worth what it moves this week's result, less its FAAB and the "
                       "drop's later value: the bar is read from scored flips", entry=reg.entry("prune_week", variant))
    show("prune_week / " + variant, r)
    sl = sorted(a[6] for a in avail_all)
    r["slope"] = {"team_weeks": len(sl), "min": round(sl[0], 5), "p10": round(sl[len(sl) // 10], 5),
                  "median": round(sl[len(sl) // 2], 5), "max": round(sl[-1], 5),
                  "weeks_where_3_points_move_under_today": sum(1 for x in sl if 3.0 * x < 0.005),
                  "smallest_gain_today_keeps_at_min_slope": round(0.005 / sl[0], 2)}
    print("slope (win points a projected point):", json.dumps(r["slope"]))
    # calibration: scored flips per projected help, by decile of projected help
    mv = sorted(moves_all, key=lambda m: m["help"])
    cal = []
    for i in range(10):
        q = mv[i * len(mv) // 10:(i + 1) * len(mv) // 10]
        if q:
            cal.append({"decile": i + 1, "n": len(q), "help_lo": round(q[0]["help"], 4), "help_hi": round(q[-1]["help"], 4),
                        "projected": round(float(np.mean([m["help"] for m in q])), 4),
                        "scored_flips": round(float(np.mean([m["flip"] for m in q])), 4),
                        "scored_gain_pts": round(float(np.mean([m["real"] for m in q])), 2),
                        "projected_gain_pts": round(float(np.mean([m["proj"] for m in q])), 2),
                        "cost_pts": round(float(np.mean([m["cost"] for m in q])), 2)})
    tot_p, tot_f = sum(m["help"] for m in mv), sum(m["flip"] for m in mv)
    cl_m = np.array([f"{m['s']}-{m['rid']}" for m in mv])
    fl = comp(np.array([m["flip"] for m in mv]), cl_m)
    hp = comp(np.array([m["help"] for m in mv]), cl_m)
    r["calibration"] = {"deciles": cal, "sum_projected_help": round(tot_p, 2), "sum_scored_flips": round(tot_f, 2),
                        "ratio": round(tot_f / tot_p, 2) if tot_p else None, "flips_per_ts": fl, "help_per_ts": hp,
                        "mean_scored_gain": round(float(np.mean([m["real"] for m in mv])), 3),
                        "mean_projected_gain": round(float(np.mean([m["proj"] for m in mv])), 3),
                        "mean_cost_pts": round(float(np.mean([m["cost"] for m in mv])), 3),
                        "by_kind": {k: {"n": sum(1 for m in mv if m["kind"] == k),
                                        "proj": round(float(np.mean([m["proj"] for m in mv if m["kind"] == k] or [0])), 2),
                                        "real": round(float(np.mean([m["real"] for m in mv if m["kind"] == k] or [0])), 2),
                                        "cost": round(float(np.mean([m["cost"] for m in mv if m["kind"] == k] or [0])), 2),
                                        "flip": round(float(np.mean([m["flip"] for m in mv if m["kind"] == k] or [0])), 4)}
                                    for k in ("K", "DEF", "skill")}}
    print("calibration:", json.dumps(r["calibration"]))
    r["ppp_mean"] = round(float(np.mean(list(ppp.values()))), 5)
    # diagnostic: the 3-point swing as a classifier of decided weeks
    av = avail_all
    swing = {}
    for hname, h in (("today", 0.005), ("derived", grid[labels.index(r["proposed"])])):
        tab = []
        for sw in range(1, 9):
            dec = [a for a in av if abs(sw * a[6]) < h]
            und = [a for a in av if abs(sw * a[6]) >= h]
            tab.append({"swing": sw, "decided": len(dec), "share_decided": round(len(dec) / len(av), 3),
                        "false_decided": round(sum(1 for a in dec if a[5] > 0) / len(dec), 3) if dec else None,
                        "not_decided_no_flip": round(sum(1 for a in und if a[5] <= 0) / len(und), 3) if und else None})
        swing[hname] = {"h": h, "table": tab}
    p90 = {s: round(float(np.percentile([a[3] for a in av if a[0] in train(s)], 90)), 2) for s in SEASONS}
    swing["p90_best_move_projected_gain"] = {"walk_forward": p90,
                                             "pooled": round(float(np.percentile([a[3] for a in av], 90)), 2),
                                             "median": round(float(np.percentile([a[3] for a in av], 50)), 2),
                                             "p99": round(float(np.percentile([a[3] for a in av], 99)), 2)}
    swing["base_flip_rate"] = round(sum(1 for a in av if a[5] > 0) / len(av), 3)
    swing["team_weeks"] = len(av)
    print("decided_swing:", json.dumps(swing))
    write(pad, "prune_week_" + cost, {"primary": r, "decided_swing": swing})
    if rec:
        reg.record("prune_week", variant, r)
        if cost == "frozen":
            reg.record("prune_week", "decided_swing", swing)


def register_extra():
    """Two diagnostics of prune_week, registered before they are scored (primary=False: neither can adopt). They were
    added after the primary's score showed its result rests on the cost term, and say so."""
    reg = protocol.Registry(REG)
    reg.register("prune_week", "min_help_repl_drop", primary=False, spec=(
        "Diagnostic, registered after the primary was scored (its result is the drop-cost term: about 12 points a "
        "move on a frozen roster). The primary exactly, except the drop's later cost is over a replacement: each "
        "later week his place holds the 4th-best free agent at his position by that week's projection "
        "(waivers.REPL_RANK 4, as waivers.DropCost floors a slot). Same grid, same units, same readings. No adoption."))
    reg.register("prune_week", "min_help_bid_only", primary=False, spec=(
        "Diagnostic, registered after the primary was scored. The primary exactly, except a move costs its bid only "
        "(x 0.39 points), R2's cost for a stream (the drop is re-added or replaced the week after). Same grid, "
        "units and readings. No adoption."))


# ------------------------------------------------------------------ later_value
def later(pad: Path, rec: bool):
    W, H = setup(pad)
    T, ppp, _, _ = team_weeks(W, H)
    grid = [0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0, 99.0]
    labels = [str(g) for g in grid[:-1]] + ["never"]
    ratio = stakes.LATER_ROS_MIN / stakes.LATER_MIN           # the per-weighted-week twin moves in the same ratio
    rows, kept, meta, n_pruned = [], [], [], 0
    all_cl = set()
    for s in SEASONS:
        for w in REG_WEEKS:
            ro = W.rost.get((s, w - 1))
            if not ro:
                continue
            held = set().union(*ro.values())
            for rid in sorted(ro):
                t = T.get((s, w, rid))
                if t is None or t.get("slope") is None or t["n"] < 6:
                    continue
                all_cl.add(f"{s}-{rid}")
                roster = t["roster"]
                d, cands = W.evaluate(s, w, roster, held)
                span = sum(A.wt(k) for k in range(w + 1, A.last_week(s) + 1))
                for c in cands:
                    if abs(c["g_now"] * t["slope"]) >= stakes.MIN_HELP:
                        continue                               # this week keeps it: LATER_MIN is not read
                    lat = c["pts"] - A.wt(w) * c["g_now"]
                    if lat >= grid[-2] * 1.01 and span and lat / span > ratio * grid[-2]:
                        continue                               # kept by every finite arm: identical, left out
                    n_pruned += 1
                    bid = W.bid(c["cls"], c["pts"] if c["cls"] == "later" else c["g_now"])
                    rp = W.rival_price(s, w, c["id"], rid)
                    won = rp is None or bid > rp
                    new = (roster - {d}) | {c["id"]}
                    val = (later_real(W, s, w, new, roster, weighted=True) - bid * FAAB) if won else 0.0
                    k_row = [bool(lat >= L or (span and lat / span > ratio * L)) for L in grid]
                    rows.append([val if k else 0.0 for k in k_row])
                    kept.append(k_row)
                    meta.append((s, f"{s}-{rid}", lat, val, won))
    M = np.array(rows)
    season = np.array([m[0] for m in meta])
    cl = np.array([m[1] for m in meta])
    print(f"candidate moves that this week does not keep (|week_help| < {stakes.MIN_HELP}): {n_pruned}")
    reg = protocol.Registry(REG)
    r = readings(M, cl, season, grid, 0.5, kept=kept, labels=labels, all_cl=sorted(all_cl),
                 sound="a move kept for its later weeks is worth the later lineup points it scores less its bid",
                 entry=reg.entry("later_value", "later_min_nested"))
    r["as_written_note"] = ("scored as registered: every candidate row of a team-week is counted as its own move "
                            f"({len(M)} moves over 48 team-seasons). A team makes one RB/WR/TE step a week, so this "
                            "sum is not a policy's result and its verdict is not used: see later_value_v2")
    r["verdict"] = dict(r["verdict"], used=False, verdict_as_scored=r["verdict"].get("verdict"),
                        verdict="not computable as a policy (see later_value_v2)")
    show("later_value / later_min_nested", r)
    bands = [(0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 1.0), (1.0, 1.5), (1.5, 2.0), (2.0, 3.0), (3.0, 4.0),
             (4.0, 6.0), (6.0, 8.0), (8.0, 12.0), (12.0, 16.0), (16.0, 24.0), (24.0, 999.0)]
    bt = []
    for lo, hi in bands:
        k = np.array([lo <= m[2] < hi for m in meta])
        if k.sum():
            x = comp(np.array([m[3] for m in meta])[k], cl[k])
            bt.append({"later_proj": f"{lo}-{hi}", "rows": int(k.sum()), "won": int(sum(m[4] for m, kk in zip(meta, k) if kk)),
                       "net_per_row": round(float(np.mean([m[3] for m, kk in zip(meta, k) if kk])), 3),
                       "per_ts": x["gain"], "z": x["z"]})
    r["bands"] = bt
    print("realised net by band of projected later gain:", json.dumps(bt))
    write(pad, "later_value", r)
    if rec:
        reg.record("later_value", "later_min_nested", r)


def register_later2():
    reg = protocol.Registry(REG)
    reg.register("later_value_v2", "later_min_plan_step", primary=True, spec=(
        "PRIMARY of later_value_v2, registered after later_value's primary was scored as written and found to sum "
        "an infeasible policy (every candidate row of a team-week counted as its own move: 22,104 moves over 48 "
        "team-seasons; a team makes one RB/WR/TE step a week, waivers.plan_top). Seen before this registration: "
        "that per-row table. The same idea on the plan's one step: per regular-season team-week (Weeks 2-14) the "
        "add-bar world's top row (most points over the drop, rank 0); in the frame only when this week does not "
        "keep it (|week_help(g_now)| < stakes.MIN_HELP at today's 0.005). Kept iff its projected later gain >= L "
        "or its later gain a weighted week > 0.1 x L (LATER_ROS_MIN, the same ratio). Realised = later-weeks "
        "lineup points scored with him in the drop's place less without (roster frozen, lineup re-picked weekly, "
        "Weeks 15-17 x 1.5) - bid x 0.39 when the claim is won (the add-bar world's bid against the real winning "
        "bid), 0 when lost. Grid L: 0, 0.25, 0.5 (today), 0.75, 1, 1.5, 2, 3, 4, 6, 8, 12, 16, 24, never. Outcome: "
        "net points a team-season against 0.5. The common rule of the registration applies (three readings, "
        "protocol.verdict with season_check, 30 team-seasons with a changed decision or 'not derivable'); no seeds."))
    reg.register("later_value_v2", "later_min_plan_step_bid1", primary=False, spec=(
        "Diagnostic of later_value_v2: the same, the bid at $1 (CLAUDE.md rule 8: a bench-depth step bids $1). "
        "No adoption."))


def later2(pad: Path, rec: bool, bid1=False):
    variant = "later_min_plan_step_bid1" if bid1 else "later_min_plan_step"
    W, H = setup(pad)
    T, ppp, _, _ = team_weeks(W, H)
    grid = [0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0, 99.0]
    labels = [str(g) for g in grid[:-1]] + ["never"]
    ratio = stakes.LATER_ROS_MIN / stakes.LATER_MIN
    rows, kept, meta = [], [], []
    all_cl, n_tw, n_top = set(), 0, 0
    for s in SEASONS:
        for w in REG_WEEKS:
            ro = W.rost.get((s, w - 1))
            if not ro:
                continue
            held = set().union(*ro.values())
            for rid in sorted(ro):
                t = T.get((s, w, rid))
                if t is None or t.get("slope") is None or t["n"] < 6:
                    continue
                all_cl.add(f"{s}-{rid}")
                n_tw += 1
                roster = t["roster"]
                d, cands = W.evaluate(s, w, roster, held)
                if not cands:
                    continue
                n_top += 1
                c = cands[0]
                if abs(c["g_now"] * t["slope"]) >= stakes.MIN_HELP:
                    continue                               # this week keeps the step: LATER_MIN is not read
                span = sum(A.wt(k) for k in range(w + 1, A.last_week(s) + 1))
                lat = c["pts"] - A.wt(w) * c["g_now"]
                bid = 1 if bid1 else W.bid(c["cls"], c["pts"] if c["cls"] == "later" else c["g_now"])
                rp = W.rival_price(s, w, c["id"], rid)
                won = rp is None or bid > rp
                new = (roster - {d}) | {c["id"]}
                real = later_real(W, s, w, new, roster, weighted=True)
                val = (real - bid * FAAB) if won else 0.0
                k_row = [bool(lat >= L or (span and lat / span > ratio * L)) for L in grid]
                rows.append([val if k else 0.0 for k in k_row])
                kept.append(k_row)
                meta.append((s, f"{s}-{rid}", lat, val, won, bid, real))
    M = np.array(rows)
    season = np.array([m[0] for m in meta])
    cl = np.array([m[1] for m in meta])
    print(f"team-weeks {n_tw}; with a top row {n_top}; top rows this week does not keep {len(M)}; mean bid "
          f"${np.mean([m[5] for m in meta]):.1f}; claims won {sum(m[4] for m in meta)}; mean projected later gain "
          f"{np.mean([m[2] for m in meta]):.2f}, scored {np.mean([m[6] for m in meta]):.2f}")
    reg = protocol.Registry(REG)
    r = readings(M, cl, season, grid, 0.5, kept=kept, labels=labels, all_cl=sorted(all_cl),
                 sound="a move kept for its later weeks is worth the later lineup points it scores less its bid",
                 entry=reg.entry("later_value_v2", variant))
    show("later_value_v2 / " + variant, r)
    bands = [(0, 0.5), (0.5, 1.0), (1.0, 2.0), (2.0, 4.0), (4.0, 8.0), (8.0, 16.0), (16.0, 999.0)]
    bt = []
    for lo, hi in bands:
        k = [m for m in meta if lo <= m[2] < hi]
        if k:
            bt.append({"later_proj": f"{lo}-{hi}", "rows": len(k), "won": int(sum(m[4] for m in k)),
                       "bid": round(float(np.mean([m[5] for m in k])), 1),
                       "scored_later": round(float(np.mean([m[6] for m in k])), 2),
                       "net_per_row": round(float(np.mean([m[3] for m in k])), 2)})
    r["bands"] = bt
    r["frame"] = {"team_weeks": n_tw, "top_rows": n_top, "units": len(M)}
    print("by band of projected later gain:", json.dumps(bt))
    write(pad, "later_value_v2" + ("_bid1" if bid1 else ""), r)
    if rec:
        reg.record("later_value_v2", variant, r)


# ------------------------------------------------------------------ claim_shape
def claim_rows(W, H):
    """This league's won waiver claims in date order, each with the best losing bid on the same player and run."""
    sps = json.loads((ROOT / ".cache" / "sleeper_players.json").read_text()) if (ROOT / ".cache" / "sleeper_players.json").exists() else {}
    rows = []
    for s in SEASONS:
        budget = float(H[s]["league"]["settings"].get("waiver_budget") or 250)
        tx = [t for w in H[s]["tx"].values() for t in w if t.get("type") == "waiver" and t.get("adds")]
        lost = defaultdict(list)
        for t in tx:
            if t.get("status") != "complete":
                for pid in t["adds"]:
                    lost[(pid, R.run_key(t))].append(float((t.get("settings") or {}).get("waiver_bid") or 0))
        spent = defaultdict(float)
        for t in sorted((t for t in tx if t.get("status") == "complete"), key=lambda t: t.get("status_updated") or 0):
            pid, rid = next(iter(t["adds"].items()))
            bid = float((t.get("settings") or {}).get("waiver_bid") or 0)
            avg_left = budget - sum(spent.values()) / 12
            spent[rid] += bid
            pos = (sps.get(pid) or {}).get("position") or ("DEF" if pid.isalpha() else None)
            if pos not in ("RB", "WR", "TE", "K", "DEF", "QB"):
                continue
            leg = int(t.get("leg") or 1)
            e = W.known.get((s, leg), {}).get(pid)
            rows.append({"season": s, "leg": leg, "t": t.get("status_updated") or 0, "pid": pid, "rid": rid, "pos": pos,
                         "bid": bid, "avg_left": avg_left, "frac": bid / avg_left if avg_left > 0 else 0.0,
                         "value": float(e[0]) if (e and pos in WV.SKILL) else 0.0,
                         "rival": max(lost.get((pid, R.run_key(t)), [-1.0]))})
    return sorted(rows, key=lambda r: (r["season"], r["t"]))


def comparables(pool_rows, pos, value, cur, k):
    """waivers.BidModel.comparables, with NEIGHBOURS = k (k None: every past claim at the position)."""
    pool = [r for r in pool_rows if r["pos"] == pos and (pos not in WV.SKILL or r["value"] > 0)]
    if not pool:
        return []
    scale = max(1.0, statistics.pstdev([r["value"] for r in pool]) or 1.0)
    out = [(1.0 / (1.0 + abs(r["value"] - value) / (0.25 * scale)) * WV.season_share(r["season"], cur)
            / WV.season_share(cur, cur), r["frac"]) for r in pool]
    out.sort(key=lambda x: -x[0])
    return out[:k] if k else out


def claims(pad: Path, rec: bool):
    W, H = setup(pad)
    rows = claim_rows(W, H)
    grid = [1, 2, 3, 5, 8, 12, 16, 24, 36, 50, 75, 100, None]
    labels = [str(g) for g in grid[:-1]] + ["all"]
    RUNG = 0.35                                            # the live starts-now rung: $1 over the 35th percentile
    M, E, WON, OVER, meta = [], [], [], [], []
    for i, c in enumerate(rows):
        past = rows[:i]
        if not any(r["pos"] == c["pos"] for r in past):
            continue
        m_row, e_row, w_row, o_row = [], [], [], []
        for k in grid:
            comps = comparables(past, c["pos"], c["value"], c["season"], k)
            fr = [(f, w) for w, f in comps]
            likely = WV.BidModel._wquant(fr, 0.5) * c["avg_left"]
            bid = int(round(WV.BidModel._wquant(fr, RUNG) * c["avg_left"])) + 1
            won = bid > c["rival"]
            # the seat is worth what its winner paid for it (revealed, in dollars); a lost seat is worth nothing
            m_row.append(FAAB * (c["bid"] - bid) if won else -FAAB * 0.0)
            e_row.append(abs(likely - c["bid"]))
            w_row.append(1.0 if won else 0.0)
            o_row.append((bid - max(c["rival"] + 1, 0.0)) if won else 0.0)
        M.append(m_row); E.append(e_row); WON.append(w_row); OVER.append(o_row)
        meta.append((c["season"], f"{c['season']}-{c['rid']}", c["pos"], c["rival"] >= 0))
    M, E, WON, OVER = (np.array(x) for x in (M, E, WON, OVER))
    season = np.array([m[0] for m in meta])
    cl = np.array([m[1] for m in meta])
    print(f"won claims scored {len(M)} of {len(rows)}; by season { {s: int((season == s).sum()) for s in SEASONS} }; "
          f"contested {sum(1 for m in meta if m[3])}")
    reg = protocol.Registry(REG)
    r = readings(M, cl, season, grid, 12, kept=None, labels=labels,
                 sound="a bid read from more or fewer past claims wins or loses real seats at real prices",
                 entry=reg.entry("claim_shape", "neighbours_nested"))
    show("claim_shape / neighbours_nested (net points: seat value less the bid, x 0.39)", r)
    ti = grid.index(12)
    side = []
    for i, lab in enumerate(labels):
        e = comp(E[:, ti] - E[:, i], cl)                   # + = smaller error than k = 12
        side.append({"k": lab, "mae_likely": round(float(E[:, i].mean()), 3), "mae_gain_per_ts": e["gain"], "mae_z": e["z"],
                     "seats_won": int(WON[:, i].sum()), "overpaid_dollars": round(float(OVER[:, i].sum()), 0),
                     "lost_contested": int(((1 - WON[:, i])).sum())})
    r["side"] = side
    r["seat_value_note"] = "a seat is valued at its winner's own bid (revealed); net = 0.39 x (that - our bid) when won"
    print("bid error and seats, by k:", json.dumps(side))
    # a second objective beside it, for the reader: seats lost count at the seat's value (already in net), nothing else
    write(pad, "claim_shape", r)
    diag = chain_fallback(pad, W, H)
    print("stream_chain_fallback:", json.dumps(diag))
    write(pad, "claim_shape_diag", diag)
    if rec:
        reg.record("claim_shape", "neighbours_nested", r)
        reg.record("claim_shape", "stream_chain_fallback", diag)


def chain_fallback(pad, W, H):
    """Diagnostics: the k-th stacked stream claim, and the fallback of a contested switch."""
    by = kdef(pad)
    T, _, _, _ = team_weeks(W, H)
    out = {"stream_chain": {}, "contest_fallback": {}}
    marg = defaultdict(list)            # k -> [(team-season, marginal net points)]
    second = defaultdict(list)          # pos -> [(team-season, scored gain of the second choice, its projected gain)]
    for s in SEASONS:
        for w in REG_WEEKS:
            ro = W.rost.get((s, w - 1))
            if not ro:
                continue
            kh = ents(set().union(*ro.values()))
            for pos in ("K", "DEF"):
                pool = by.get((s, w, pos), {})
                free = sorted((e for e in pool if e not in kh), key=lambda e: (-pool[e]["pred"], e))
                rate = WV.CONTEST_RATE[pos]["any"]
                p_lost = rate * (1 - WV.CONTEST_WIN[pos])
                for rid in sorted(ro):
                    mine = [e for e in ents(ro[rid]) if e in pool]
                    if not mine or not free:
                        continue
                    inc = max(mine, key=lambda e: (pool[e]["pred"], e))
                    chain = [c for c in free if pool[c]["pred"] - pool[inc]["pred"] >= STREAM_BAR][:6]
                    for k, c in enumerate(chain, 1):
                        reach = p_lost ** (k - 1)
                        gain = pool[c]["actual"] - pool[inc]["actual"]
                        marg[k].append((f"{s}-{rid}", reach * (1 - p_lost) * gain - (FAAB if k > 1 else 0.0), gain))
                    if len(free) > 1:
                        c2 = free[1]
                        second[pos].append((f"{s}-{rid}", pool[c2]["actual"] - pool[inc]["actual"],
                                            pool[c2]["pred"] - pool[inc]["pred"]))
    last = 0
    for k in range(1, 7):
        v = marg.get(k, [])
        x = comp(np.array([a[1] for a in v]), np.array([a[0] for a in v])) if v else {"gain": 0, "se": None, "z": None, "n": 0}
        mean = float(np.mean([a[1] for a in v])) if v else 0.0
        tot, se, z = D.tot_se(np.array([a[1] for a in v]), np.array([a[0] for a in v])) if v else (0, None, None)
        out["stream_chain"][str(k)] = {"claims": len(v), "team_seasons": x["n"], "marginal_net_per_claim": round(mean, 4),
                                       "scored_gain_if_lands": round(float(np.mean([a[2] for a in v])), 3) if v else None,
                                       "total": round(tot, 2), "se": None if se is None else round(se, 2),
                                       "z": None if z is None else round(z, 2)}
        if z is not None and tot > 0 and z >= 1.0 and last == k - 1:
            last = k
    out["stream_chain"]["derived"] = last
    out["stream_chain"]["today"] = WV.STREAM_CHAIN
    out["stream_chain"]["note"] = ("marginal net = chance the k - 1 claims above all lost (contest rate x (1 - seats won "
                                   "when contested), measured) x chance this one lands x its scored gain over the "
                                   "incumbent, less a dollar held back (0.39 points) from the second claim on")
    for pos in ("K", "DEF"):
        v = [a for a in second[pos] if a[2] >= WV.PIVOT_GAIN]
        allv = second[pos]
        x = comp(np.array([a[1] for a in v]), np.array([a[0] for a in v]))
        tot, se, z = D.tot_se(np.array([a[1] for a in v]), np.array([a[0] for a in v]))
        cells = {str(round(0.1 * i, 1)): round(0.1 * i * (1 - WV.CONTEST_WIN[pos]) * float(np.mean([a[1] for a in v])), 3)
                 for i in range(0, 7)} if v else {}
        out["contest_fallback"][pos] = {"second_choices_over_the_switch_bar": len(v), "of": len(allv),
                                        "scored_gain_of_second_choice": round(float(np.mean([a[1] for a in v])), 3) if v else None,
                                        "z": None if z is None else round(z, 2), "team_seasons": x["n"],
                                        "expected_points_by_contest_rate": cells}
    out["contest_fallback"]["today"] = WV.CONTEST_FALLBACK
    out["contest_fallback"]["note"] = ("naming a second choice costs nothing in this replay (same drop, bid only if the "
                                       "first claim loses), so its expected value is the contest rate x (1 - seats won) "
                                       "x the second choice's scored gain: above 0 at every rate if that gain is above "
                                       "0. No cost side: the rate from which it gains is not identified by points")
    return out


def skip(pad: Path, rec: bool):
    res = {"verdict": "skipped: derived in reports/redo_r2_bars_rungs.md",
           "why": "reports/constants_status.md row 10 classes MIN_START_GAIN 0.3, SOON_P 0.5 and SOON_GAIN 1.0 "
                  "MEASURED-STANDS (R2; SOON_* thin: 2-6 bids change), so the registered condition for scoring is "
                  "not met; nothing was scored", "seeds": 0}
    print(json.dumps(res))
    if rec:
        protocol.Registry(REG).record("bid_class", "class_cuts_nested", res)


def world(pad: Path):
    W, H = setup(pad)
    T, ppp, sd_m, sd_t = team_weeks(W, H)
    ts = {(s, rid) for (s, w, rid) in T}
    by = kdef(pad)
    print(f"team-seasons {len(ts)}; team-weeks {len(T)}; with a matchup {sum(1 for t in T.values() if t.get('slope') is not None)}; "
          f"seats {len(W.seats)}; K/DEF week-cells {len(by)}; margin SD {sd_m}")
    assert len(ts) == 48, len(ts)


if __name__ == "__main__":
    cmd, pad = sys.argv[1], Path(sys.argv[2])
    rec = "--record" in sys.argv
    cost = next((a.split("=")[1] for a in sys.argv if a.startswith("--cost=")), "frozen")
    {"world": lambda: world(pad), "prune": lambda: prune(pad, rec, cost), "register-extra": register_extra, "later": lambda: later(pad, rec),
     "claims": lambda: claims(pad, rec), "register-later2": register_later2,
     "later2": lambda: later2(pad, rec, "--bid1" in sys.argv), "skip": lambda: skip(pad, rec)}[cmd]()
