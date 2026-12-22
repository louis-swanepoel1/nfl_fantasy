"""Start/Sit close calls: higher number, or the pick that maximises the chance to win?
(reports/research_ceiling_floor.md; owner, 23 Dec 2026: "Test first".)

The hypothesis (fantasy creators; one source says the gain is about nothing): on a close call an
underdog should start the higher-ceiling player and a favourite the safer one. Today the higher
number (median-based) always wins.

Unit: a close-call PAIR. For every team-week of this league (2023-25 Weeks 2-14, 2026 Weeks 2-14,
regular season: both an opponent and a median game), the median lineup (lineup.best_lineup on
chance x median if he plays, as research_win_lineup.py), then every (starter, bench player) pair
where the bench player could take the starter's place (lineup.feasible), both are QB/RB/WR/TE and
expected to play (chance >= 0.9), and the starter's number leads by 0 to 3 points.

    rule (a)  start the starter (the higher number; today)
    rule (b)  start whichever of the two gives the higher simulated P(beat opponent) + P(beat the
              league median), everything else fixed: my other starters, the opponent's and the
              field's lineups as they set them; player distributions fitted on earlier weeks only
              (sim.fit), same-game correlations on earlier weeks only (sim_fit.corr_fit); 5,000
              simulated weeks (seed A). Its simulated gain is re-read on 10,000 independent weeks (seed B).

Outcome: actual win points (matchup win + median-game win, Sleeper's players_points) under each
rule; the difference is non-zero only where (b) disagrees with (a). SEs clustered by team-week
(and by week). Inputs are RECONSTRUCTED (walk-forward decision-matrix values and sim.fit
distributions): the ledger holds served ranges for every team only from 2026 Week 15.

    python3 scripts/research_ceiling_floor.py register          # before any run
    python3 scripts/research_ceiling_floor.py run 2025 [--out DIR]
    python3 scripts/research_ceiling_floor.py report [--out DIR]
Offline research; reads .cache, writes only to --out (never the cache). No live code reads this.
"""
from __future__ import annotations

import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import league_backtest as LB  # noqa: E402
import lineup as LU  # noqa: E402
import protocol as P  # noqa: E402
import research_win_lineup as RW  # noqa: E402
import sim  # noqa: E402
import sim_fit as SF  # noqa: E402
import win_lineup as WL  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REG = P.REGISTRY_DIR / "ceiling_floor_20261223.jsonl"
IDEA = "ceiling_floor_close_call"
WEEKS = {2023: range(2, 15), 2024: range(2, 15), 2025: range(2, 15), 2026: range(2, 15)}
N_A, N_B = 5000, 10000
SEED_A, SEED_B = 11, 29
SKILL = ("QB", "RB", "WR", "TE")
GAP_MAX = 3.0
GAPS = (1.5, 3.0)
BANDS = (("underdog", 0.0, 0.4), ("even", 0.4, 0.6), ("favourite", 0.6, 1.01))
VARIANTS = {
    "pwin_both_le1.5": (True, "PRIMARY. Pairs with median gap <= 1.5. Rule (b) = the one of the two with the higher "
                        "simulated P(beat opponent) + P(beat league median) on seed A, no bar. Outcome: actual win "
                        "points (h2h + median game) of (b) minus (a) per pair, SE clustered by team-week. Adopt only "
                        "if pooled z >= 2 and 2026 is not worse (difference >= 0); else the higher number stays."),
    "pwin_both_le3": (False, "Same rule and outcome on pairs with gap <= 3."),
    "pwin_h2h_le1.5": (False, "Rule = higher simulated P(beat opponent) only; outcome = actual matchup wins; gap <= 1.5."),
    "pwin_h2h_le3": (False, "As pwin_h2h_le1.5, gap <= 3."),
    "pwin_both_bar01_le3": (False, "As pwin_both_le3 but (b) switches only at +0.01 simulated win points."),
    "creators_le1.5": (False, "The creators' rule as stated: pre-game P(beat opponent) < 0.4 -> the higher p90 of the two; "
                       "> 0.6 -> the higher p10; else the higher number. Outcome: actual matchup wins; gap <= 1.5."),
    "creators_le3": (False, "As creators_le1.5, gap <= 3."),
}


def register():
    reg = P.Registry(REG)
    for v, (primary, spec) in VARIANTS.items():
        if reg.entry(IDEA, v) is None:
            reg.register(IDEA, v, spec, primary=primary)
    print(P.registry_table(REG))


def projections(raw: list[dict], out: Path) -> dict:
    """research_win_lineup.projections without writing to the cache (extra weeks go to --out)."""
    proj = json.loads((SF.CACHE / "sim_proj.json").read_text())
    if RW.PROJ_EXTRA.exists():
        proj.update(json.loads(RW.PROJ_EXTRA.read_text()))
    mine = out / "proj_extra.json"
    extra = json.loads(mine.read_text()) if mine.exists() else {}
    proj.update(extra)
    need = {(s, w) for s in WEEKS for w in WEEKS[s]}
    missing = sorted({(r["season"], r["week"]) for r in raw if SF.row_key(r) not in proj} & need)
    if not missing:
        return proj
    import matrix as M
    choice, helped = M.load_selection()
    for s, w in missing:
        before = [r for r in raw if (r["season"], r["week"]) < (s, w)]
        models = M.Models(before, s, helped)
        for r in raw:
            if (r["season"], r["week"]) != (s, w):
                continue
            v = models.predict(r, choice.get(r["pos"], "all"))[0]
            if v is None:
                v = r.get("sleeper") if r.get("sleeper") is not None else M.base_value(r)
            extra[SF.row_key(r)] = round(v, 3) if v is not None else None
        print(f"proj {s} W{w}", flush=True)
        mine.write_text(json.dumps(extra))
    proj.update(extra)
    return proj


def _q(xs: list[float], p: float) -> float:
    s = sorted(xs)
    return s[min(len(s) - 1, int(p * len(s)))]


def run(season: int, out: Path) -> dict:
    t0 = time.time()
    raw = [r for r in SF.load_rows() if r["season"] <= season]
    proj = projections(raw, out)
    rows = SF.attach(raw, proj)
    pr = SF.pairs(SF.normal_scores(rows), SF.opponents())
    params0 = sim.load_params()
    scoring = SF.sim_scoring()
    idx = LB.player_index(raw, proj, season)
    _, opp_by_week = LB.schedule_info(season)
    lid = SF.LEAGUES.get(season) or json.loads((ROOT / "config.json").read_text())["league_id"]
    league = json.loads((SF.CACHE / f"sim_league_{lid}.json").read_text())
    slots = LU.starting_slots(league["roster_positions"])
    median_game = bool(league["settings"].get("league_average_match"))
    pairs_out, teams_out, tails = [], [], []
    for week in WEEKS[season]:
        params = sim.fit(rows, season, week)
        params.update(spread=params0.get("spread", {}), lineup_dnp_factor=params0.get("lineup_dnp_factor", 1.0),
                      corr=SF.corr_fit(pr, season, week))
        dnp = params["lineup_dnp_factor"]
        mw = SF.league_weeks(season, [week])[week]
        sl = LB.sleeper_week(season, week, scoring)
        topp = opp_by_week.get(week, {})
        rosters, all_rows = {}, []
        for m in mw:
            ps = [{**p, "opp": topp.get(p["team"])} for p in LB.roster_players(m.get("players"), week, idx, sl)]
            ps = [p for p in ps if p["team"] in topp]
            rosters[m["roster_id"]] = ps
            all_rows.extend(ps)
        draws = {"A": WL.player_draws(all_rows, params, N_A, SEED_A), "B": WL.player_draws(all_rows, params, N_B, SEED_B)}
        real = {m["roster_id"]: m for m in mw}
        set_tot = {s: {rid: WL.team_total([p for p in (m.get("starters") or []) if p and p != "0"], draws[s], dnp, n)
                       for rid, m in real.items()} for s, n in (("A", N_A), ("B", N_B))}
        for m in mw:
            rid, mid = m["roster_id"], m.get("matchup_id")
            opp_m = next((x for x in mw if x.get("matchup_id") == mid and x["roster_id"] != rid), None) if mid else None
            if opp_m is None:
                continue
            pool = [p for p in rosters[rid] if p.get("p_play", 1.0) > 0]
            by_id = {p["id"]: p for p in pool}
            value = {p["id"]: RW.median_value(p, params) for p in pool}
            others = [r for r in real if r != rid]
            env = {s: (set_tot[s][opp_m["roster_id"]],
                       WL.median_bar([set_tot[s][r] for r in others]) if median_game else None) for s in ("A", "B")}
            base = [i for i in LU.best_lineup(slots, pool, value) if i]
            vec = {s: {i: WL.masked(draws[s][i]) for i in by_id if i in draws[s]} for s in ("A", "B")}
            zero = {"A": [0.0] * N_A, "B": [0.0] * N_B}
            tot = {s: [sum(xs) for xs in zip(*(vec[s].get(i, zero[s]) for i in base))] for s in ("A", "B")}
            wp = {s: WL.win_points(tot[s], *env[s]) for s in ("A", "B")}
            pts = m.get("players_points") or {}
            opp_pts = float(opp_m.get("points") or 0.0)
            other_pts = sorted(float(real[r].get("points") or 0.0) for r in others)
            bar_pts = other_pts[len(others) // 2] if median_game and len(others) >= 3 else None
            a_tot = sum(float(pts.get(i) or 0.0) for i in base)

            def actual(t):
                return [1.0 if t > opp_pts else 0.5 if t == opp_pts else 0.0,
                        1.0 if bar_pts is not None and t > bar_pts else 0.0]
            teams_out.append({"season": season, "week": week, "team": rid, "p_h2h": round(wp["A"][0], 4),
                              "p_med": round(wp["A"][1], 4), "actual": actual(a_tot)})
            # Tail calibration: every rostered skill player expected to play, against the draws rule (b) reads.
            for p in pool:
                d = draws["B"].get(p["id"])
                if p["pos"] not in SKILL or d is None or d["pp"] < sim.EXPECTED_P or p["id"] not in pts:
                    continue
                x, v = float(pts.get(p["id"]) or 0.0), sorted(vec["B"][p["id"]])
                lo = sum(1 for y in v if y < x)
                eq = sum(1 for y in v if y == x)
                tails.append({"season": season, "week": week, "pos": p["pos"], "u": round((lo + eq / 2) / len(v), 4),
                              "start": p["id"] in base, "pts": x, "p10": _q(v, 0.10), "p50": _q(v, 0.5), "p90": _q(v, 0.90)})

            def sound(i):
                return by_id[i]["pos"] in SKILL and i in vec["A"] and draws["A"][i]["pp"] >= sim.EXPECTED_P
            pos_of = {i: by_id[i]["pos"] for i in by_id}
            for s_id in base:
                if not sound(s_id):
                    continue
                keep = [pos_of[x] for x in base if x != s_id]
                for b in pool:
                    b_id = b["id"]
                    if b_id in base or not sound(b_id) or value.get(b_id, 0.0) <= 0:
                        continue
                    gap = value[s_id] - value[b_id]
                    if gap < 0 or gap > GAP_MAX or not LU.feasible(keep + [pos_of[b_id]], slots):
                        continue
                    sw = {}
                    for s in ("A", "B"):
                        t2 = [t - x + y for t, x, y in zip(tot[s], vec[s][s_id], vec[s][b_id])]
                        sw[s] = WL.win_points(t2, *env[s])
                    va, vb = vec["A"][s_id], vec["A"][b_id]
                    pairs_out.append({
                        "season": season, "week": week, "team": rid, "s": s_id, "b": b_id,
                        "pos": [pos_of[s_id], pos_of[b_id]], "gap": round(gap, 3),
                        "p_h2h": round(wp["A"][0], 4), "p_med": round(wp["A"][1], 4),
                        "simA": [list(wp["A"]), list(sw["A"])], "simB": [list(wp["B"]), list(sw["B"])],
                        "p10": [_q(va, 0.10), _q(vb, 0.10)], "p90": [_q(va, 0.90), _q(vb, 0.90)],
                        "pts": [float(pts.get(s_id) or 0.0), float(pts.get(b_id) or 0.0)],
                        "act": [actual(a_tot), actual(a_tot - float(pts.get(s_id) or 0.0) + float(pts.get(b_id) or 0.0))]})
        print(f"{season} W{week}: {sum(1 for r in pairs_out if r['week'] == week)} pairs ({time.time() - t0:.0f}s)", flush=True)
    res = {"pairs": pairs_out, "teams": teams_out, "tails": tails}
    (out / f"ceiling_floor_{season}.json").write_text(json.dumps(res))
    return res


# ---- report -----------------------------------------------------------------------------------------
def mean_se(xs: list[float], groups: list) -> tuple[float, float]:
    """Mean and its SE clustered by group (sum of per-cluster residual sums, squared)."""
    n = len(xs)
    if not n:
        return 0.0, 0.0
    m = sum(xs) / n
    g = defaultdict(float)
    for x, k in zip(xs, groups):
        g[k] += x - m
    G = len(g)
    if G < 2:
        return m, float("nan")
    return m, math.sqrt(G / (G - 1) * sum(v * v for v in g.values())) / n


def pick_b(r: dict, variant: str) -> int:
    """0 = the starter (higher number), 1 = the bench player, under a variant's rule."""
    a, b = r["simA"]
    if variant.startswith("creators"):
        if r["p_h2h"] < 0.4:
            return 1 if r["p90"][1] > r["p90"][0] else 0
        if r["p_h2h"] > 0.6:
            return 1 if r["p10"][1] > r["p10"][0] else 0
        return 0
    if "h2h" in variant:
        return 1 if b[0] > a[0] else 0
    bar = 0.01 if "bar01" in variant else 0.0
    return 1 if (b[0] + b[1]) - (a[0] + a[1]) > bar + 1e-12 else 0


def outcome(r: dict, k: int, variant: str) -> tuple[float, float, float]:
    """(headline, h2h, median) actual win points of pick k minus the starter's."""
    h = r["act"][k][0] - r["act"][0][0]
    m = r["act"][k][1] - r["act"][0][1]
    return (h if ("h2h" in variant or variant.startswith("creators")) else h + m), h, m


def summarise(pairs: list[dict], variant: str) -> dict:
    gap = 1.5 if "le1.5" in variant else 3.0
    rows = [r for r in pairs if r["gap"] <= gap]

    def cell(sub):
        if not sub:
            return {"n": 0}
        ks = [pick_b(r, variant) for r in sub]
        o = [outcome(r, k, variant) for r, k in zip(sub, ks)]
        tw = [(r["season"], r["week"], r["team"]) for r in sub]
        wk = [(r["season"], r["week"]) for r in sub]
        d, se = mean_se([x[0] for x in o], tw)
        _, se_w = mean_se([x[0] for x in o], wk)
        simb = [(r["simB"][k][0] + r["simB"][k][1]) - (r["simB"][0][0] + r["simB"][0][1]) for r, k in zip(sub, ks)]
        dis = [x for x, k in zip(o, ks) if k]
        return {"n": len(sub), "team_weeks": len(set(tw)), "disagree": sum(ks), "disagree_rate": round(sum(ks) / len(sub), 4),
                "diff": round(d, 5), "se": round(se, 5), "se_week": round(se_w, 5),
                "z": round(d / se, 2) if se and se == se and se > 0 else None,
                "h2h": round(sum(x[1] for x in o) / len(o), 5), "med": round(sum(x[2] for x in o) / len(o), 5),
                "net_h2h": sum(x[1] for x in dis), "net_med": sum(x[2] for x in dis),
                "flips": sum(1 for x in dis if x[1] or x[2]),
                "sim_b": round(sum(simb) / len(simb), 5),
                "pts_disagree": round(sum(r["pts"][1] - r["pts"][0] for r, k in zip(sub, ks) if k) / max(1, sum(ks)), 2),
                "starter_outscored": round(sum(1 for r in sub if r["pts"][0] > r["pts"][1]) / len(sub), 4)}
    res = {"pooled": cell(rows)}
    for y in sorted({r["season"] for r in rows}):
        res[str(y)] = cell([r for r in rows if r["season"] == y])
    for name, lo, hi in BANDS:
        res[name] = cell([r for r in rows if lo <= r["p_h2h"] < hi])
    return res


def tail_table(tails: list[dict]) -> dict:
    out = {}

    def cell(sub):
        n = len(sub)
        if not n:
            return {"n": 0}
        lo, hi = sum(1 for r in sub if r["u"] < 0.10) / n, sum(1 for r in sub if r["u"] > 0.90) / n
        se = math.sqrt(0.1 * 0.9 / n)
        return {"n": n, "below_p10": round(lo, 4), "above_p90": round(hi, 4), "z_lo": round((lo - 0.1) / se, 2),
                "z_hi": round((hi - 0.1) / se, 2), "above_p50": round(sum(1 for r in sub if r["u"] > 0.5) / n, 4),
                "zero": round(sum(1 for r in sub if r["pts"] == 0) / n, 4)}
    out["all"] = cell(tails)
    out["starters"] = cell([r for r in tails if r["start"]])
    out["bench"] = cell([r for r in tails if not r["start"]])
    for p in SKILL:
        out[p] = cell([r for r in tails if r["pos"] == p])
    for y in sorted({r["season"] for r in tails}):
        out[str(y)] = cell([r for r in tails if r["season"] == y])
    return out


def odds_table(teams: list[dict]) -> dict:
    out = {}
    for name, lo, hi in BANDS:
        sub = [t for t in teams if lo <= t["p_h2h"] < hi]
        if sub:
            out[name] = {"n": len(sub), "sim": round(sum(t["p_h2h"] for t in sub) / len(sub), 4),
                         "won": round(sum(t["actual"][0] for t in sub) / len(sub), 4)}
    return out


def report(out: Path) -> dict:
    pairs, teams, tails = [], [], []
    for y in WEEKS:
        f = out / f"ceiling_floor_{y}.json"
        if f.exists():
            d = json.loads(f.read_text())
            pairs += d["pairs"]
            teams += d["teams"]
            tails += d["tails"]
    reg = P.Registry(REG)
    res = {"n_team_weeks": len(teams), "variants": {}, "tails": tail_table(tails), "odds": odds_table(teams)}
    for v in VARIANTS:
        s = summarise(pairs, v)
        res["variants"][v] = s
        reg.record(IDEA, v, {k: s[k] for k in ("pooled", "2026") if k in s})
    (out / "ceiling_floor_report.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--out" not in args and args[:1] != ["register"]:
        sys.exit("give --out DIR (this script never writes to the cache)")
    out_dir = Path(args[args.index("--out") + 1]) if "--out" in args else None
    if args[:1] == ["register"]:
        register()
    elif args[:1] == ["run"]:
        out_dir.mkdir(parents=True, exist_ok=True)
        run(int(args[1]), out_dir)
    elif args[:1] == ["report"]:
        report(out_dir)
    else:
        print(__doc__)
