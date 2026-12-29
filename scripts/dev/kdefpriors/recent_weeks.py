"""kdef.RECENT_WEEKS derived on facts (task 1 of the K/DEF priors job; research only, standard library).

    python scripts/dev/kdefpriors/recent_weeks.py register     # the idea and its grid, before any score
    python scripts/dev/kdefpriors/recent_weeks.py score        # hit rates, nested pick, verdict; Registry.record

kdef.RECENT_WEEKS (3) decides who a team's kicker is on the live Sleeper roster (kdef.team_kickers). Past Sleeper
rosters are not stored, so the decision is replayed on nflverse facts: the candidates are the kickers on the team's
weekly roster that week with status ACT (roster_weekly_<season>.csv, the stand-in for "Sleeper lists him Active on
the team"), and the rule is team_kickers' without the depth-chart flag (not in the weekly roster): a candidate who
kicked for the team within the last k weeks is its kicker; with none, the only candidate, else the latest to kick
for the team, else the lowest id. Truth: the one kicker with a stat line for the team that week.
"""
from __future__ import annotations

import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol as P  # noqa: E402
from sources import nflverse_team  # noqa: E402
from stats import paired_diff  # noqa: E402

RAW = ROOT / ".cache" / "seasonwt" / "raw"
REG = ROOT / "reports" / "registry" / "kdef_priors_20261228.jsonl"
RES = ROOT / "reports" / "research_kdef_priors.json"
IDEA, TODAY = "kdef_priors.kdef.RECENT_WEEKS", 3
GRID = [0, 1, 2, 3, 4, 5, 6, 7, 8, 17]       # 17 = any earlier week of the season (the bound)
ROUND2 = [0]     # added after the first read put the pick on the edge (1): 0 = nobody counts as recent, the rule falls
#                  to "the only candidate, else the latest to kick for the team" (the lower bound)
SEASONS = list(P.seasons_for("K", wide=True))
SPEC = (f"kdef.RECENT_WEEKS (a kicker who kicked for his team within this many weeks is its kicker), today {TODAY}. "
        f"Grid {GRID} (17 = any earlier week this season, the bound; integers: no half step). No served K number reads "
        "it (it chooses which kicker cards exist), so it is scored on its own module's outcome, named here before "
        "scoring: over every regular-season team-week 2013-26 in which exactly one kicker has a stat line for the "
        "team, replay kdef.team_kickers on facts (candidates = kickers ACT on the team's nflverse weekly roster that "
        "week; the depth-chart flag is not replayable and is left out) and count a HIT when the rule names that "
        "kicker and nobody else. Misses of both kinds are reported: 'wrong' (the man who kicked is not named) and "
        "'extra' (he is named with another). Objective: miss rate (1 - hit rate), seasons at equal weight. PRIMARY "
        "nested_wf: season Y reads the k with the lowest miss rate over all scored seasons before Y (2013 reads "
        "today's; ties nearest today's, then the lower), against k = 3 (the control, exactly 0), paired by team-week, "
        "SE clustered by team-season. Verdict: protocol.verdict, sound path with protocol.season_check, 2021-26 in "
        "the check, 2013-2020 pooled only; pooled z >= -1 and targeted z >= -1 (targeted = team-weeks where the two "
        "arms name different kickers). Pick-right does not apply (no ranked number). Three readings: the nested "
        "pick for 2027, the pooled optimum with a team-season bootstrap 95% interval (1,000, seed 20261228), the "
        "plateau centre. Diagnostics: every k held for all seasons; six_season_only; week bands 1-6, 7-12, 13+. "
        "Not replayed, said in the report: Sleeper's Active flag and depth chart at build time, and injury status.")


def load(s: int):
    kicked = defaultdict(dict)            # (team, week) -> {gsis: True}
    with (RAW / f"stats_player_week_{s}.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("position") == "K" and r.get("season_type", "REG") == "REG" and r.get("player_id"):
                kicked[(nflverse_team(r["team"]), int(r["week"]))][r["player_id"]] = True
    roster = defaultdict(set)
    with (RAW / f"roster_weekly_{s}.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("position") == "K" and r.get("game_type", "REG") == "REG" and r.get("status") == "ACT" \
                    and r.get("gsis_id") and r.get("team"):
                roster[(nflverse_team(r["team"]), int(float(r["week"])))].add(r["gsis_id"])
    return kicked, roster


def named(cands, last: dict, week: int, k: int) -> frozenset:
    recent = [c for c in cands if last.get(c) is not None and last[c] >= week - k]
    if recent:
        return frozenset(recent)
    if not cands:
        return frozenset()
    return frozenset([min(cands, key=lambda c: (-(last.get(c) or 0), c))])


def rows():
    out = []
    for s in SEASONS:
        kicked, roster = load(s)
        for (team, w), who in sorted(kicked.items()):
            if len(who) != 1:
                continue
            actual = next(iter(who))
            cands = sorted(roster.get((team, w), ()))
            last = {}
            for c in cands:
                ws = [x for (t, x), g in kicked.items() if t == team and x < w and c in g]
                last[c] = max(ws) if ws else None
            r = {"season": s, "week": w, "team": team, "on_roster": actual in cands, "cands": len(cands)}
            for k in GRID:
                nm = named(cands, last, w, k)
                r[k] = (nm, "hit" if nm == {actual} else "extra" if actual in nm else "wrong")
            out.append(r)
    return out


def cmp(rs, ka, kb) -> dict:
    """Is kb's miss rate lower than ka's (+ = kb better)? Paired by team-week, clustered by team-season."""
    if not rs:
        return {"n": 0}
    ea = [0.0 if r[ka(r) if callable(ka) else ka][1] == "hit" else 1.0 for r in rs]
    eb = [0.0 if r[kb(r) if callable(kb) else kb][1] == "hit" else 1.0 for r in rs]
    d = paired_diff(ea, eb, [(r["season"], r["team"]) for r in rs])
    se = d["se"]
    return {"n": d["n"], "mae_a": d["loss_a"], "mae_b": d["loss_b"], "gain": d["mean"], "se": se,
            "z": None if se is None else (d["mean"] / se if se else (0.0 if d["mean"] == 0 else None)),
            "pct": d["mean"] / d["loss_a"] if d["loss_a"] else None}


def miss(rs, k, seasons) -> float:
    per = []
    for s in seasons:
        x = [r for r in rs if r["season"] == s]
        per.append(sum(r[k][1] != "hit" for r in x) / len(x))
    return sum(per) / len(per)


def best(rs, seasons) -> int:
    sc = {k: miss(rs, k, seasons) for k in GRID}
    lo = min(sc.values())
    return min((k for k in GRID if sc[k] <= lo + 1e-12), key=lambda k: (abs(k - TODAY), k))


def pool(per):
    n = len(per)
    g = sum(d["gain"] for d in per.values()) / n
    se = math.sqrt(sum(d["se"] ** 2 for d in per.values())) / n
    return {"gain": g, "se": se, "z": g / se if se else (0.0 if g == 0 else None), "seasons": n,
            "miss_a": sum(d["mae_a"] for d in per.values()) / n, "miss_b": sum(d["mae_b"] for d in per.values()) / n}


def evaluate(rs, seasons, pick_of) -> dict:
    per = {s: cmp([r for r in rs if r["season"] == s], TODAY, pick_of[s]) for s in seasons}
    tg = [r for r in rs if r["season"] in seasons and r[pick_of[r["season"]]][0] != r[TODAY][0]]
    sub = cmp(tg, TODAY, lambda r: pick_of[r["season"]])
    v = P.verdict(per, subset=({k: sub[k] for k in ("gain", "se", "z", "n", "pct")} if sub.get("n") else None),
                  sound="a window read from who actually kicked, chosen only on earlier seasons",
                  seasons=tuple(seasons), pooled_only=P.pooled_only_seasons(tuple(seasons)))
    return {"seasons": per, "pooled": pool(per), "targeted": sub,
            "verdict": {k: v.get(k) for k in ("adopt", "verdict", "path", "reasons", "season_block", "guard")}}


def r6(o):
    if isinstance(o, dict):
        return {str(k): r6(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [r6(v) for v in o]
    return round(o, 6) if isinstance(o, float) else o


def score():
    import random
    reg = P.Registry(REG)
    rs = rows()
    picks = {s: (TODAY if i == 0 else best(rs, SEASONS[:i])) for i, s in enumerate(SEASONS)}
    nxt = best(rs, SEASONS)
    prim = evaluate(rs, SEASONS, picks)
    fixed = {}
    for k in GRID:
        x = [r for r in rs]
        kinds = {t: sum(r[k][1] == t for r in x) / len(x) for t in ("hit", "extra", "wrong")}
        fixed[k] = {"miss_rate_equal_seasons": miss(rs, k, SEASONS), **kinds,
                    "vs_today": {a: b for a, b in evaluate(rs, SEASONS, dict.fromkeys(SEASONS, k)).items() if a != "seasons"},
                    "season_miss": {s: miss(rs, k, [s]) for s in SEASONS}}
    six = list(P.ADOPT_SEASONS)
    p6 = {s: (TODAY if i == 0 else best(rs, six[:i])) for i, s in enumerate(six)}
    bands = {"weeks 1-6": lambda w: w <= 6, "weeks 7-12": lambda w: 7 <= w <= 12, "weeks 13+": lambda w: w >= 13}
    cells = {}
    for n, f in bands.items():
        x = [r for r in rs if f(r["week"])]
        cells[n] = {"n": len(x), "optimum": best(x, SEASONS), "miss": {k: miss(x, k, SEASONS) for k in GRID}}
    # the pooled optimum's team-season bootstrap interval; plateau = within 1 SE (paired) of the best
    rng = random.Random(20261228)
    by = defaultdict(list)
    for r in rs:
        by[(r["season"], r["team"])].append(r)
    keys = {s: [c for c in by if c[0] == s] for s in SEASONS}
    draws = []
    for _ in range(1000):
        sc = dict.fromkeys(GRID, 0.0)
        for s in SEASONS:
            samp = [r for c in rng.choices(keys[s], k=len(keys[s])) for r in by[c]]
            for k in GRID:
                sc[k] += sum(r[k][1] != "hit" for r in samp) / len(samp)
        lo = min(sc.values())
        draws.append(min((k for k in GRID if sc[k] <= lo + 1e-12), key=lambda k: (abs(k - TODAY), k)))
    draws.sort()
    plateau = [k for k in GRID if k == nxt or (lambda g: g["gain"] <= g["se"])(
        pool({s: cmp([r for r in rs if r["season"] == s], k, nxt) for s in SEASONS}))]
    passes = bool(prim["verdict"]["adopt"])
    outcome = "DERIVED-OFF" if passes and nxt != TODAY else "MEASURED-STANDS"
    res = r6({"today": TODAY, "grid": GRID, "team_weeks": len(rs), "actual_on_act_roster": sum(r["on_roster"] for r in rs) / len(rs),
              "two_or_more_candidates": sum(r["cands"] >= 2 for r in rs) / len(rs),
              "nested_pick_2027": nxt, "picks_by_season": picks, "primary": prim,
              "readings": {"optimum": nxt, "interval95": [draws[25], draws[974]], "plateau": plateau,
                           "plateau_centre": plateau[(len(plateau) - 1) // 2], "share_at_today": draws.count(TODAY) / 1000},
              "fixed_grid": fixed, "cells": cells,
              "six_season_only": {"pick_2027": best([r for r in rs if r["season"] in six], six), "picks": p6,
                                  **evaluate(rs, six, p6)},
              "outcome": outcome,
              "why": ("the nested walk passes and picks a value other than today's" if outcome == "DERIVED-OFF" else
                      "the nested pick for 2027 is today's value" if nxt == TODAY else "the primary fails")})
    reg.record(IDEA, "nested_wf", {k: res[k] for k in ("today", "nested_pick_2027", "picks_by_season", "primary",
                                                       "readings", "outcome", "why")})
    for k in GRID:
        reg.record(IDEA, f"fixed {k}", res["fixed_grid"][str(k)])
    reg.record(IDEA, "cells", res["cells"])
    reg.record(IDEA, "six_season_only", res["six_season_only"])
    allres = json.loads(RES.read_text()) if RES.exists() else {}
    allres.setdefault("k", {})["RECENT_WEEKS"] = res
    RES.write_text(json.dumps(allres, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: res[k] for k in ("team_weeks", "actual_on_act_roster", "two_or_more_candidates",
                                          "nested_pick_2027", "picks_by_season", "readings", "outcome")}))
    for k in GRID:
        f = res["fixed_grid"][str(k)]
        print(k, f["miss_rate_equal_seasons"], f["extra"], f["wrong"], f["vs_today"]["pooled"]["z"], f["vs_today"]["verdict"]["verdict"])
    print("primary", res["primary"]["pooled"], res["primary"]["verdict"], res["primary"]["targeted"])


if __name__ == "__main__":
    reg = P.Registry(REG)
    if reg.primary(IDEA) is None:
        reg.register(IDEA, "nested_wf", SPEC, primary=True)
        for k in [k for k in GRID if k not in ROUND2]:
            reg.register(IDEA, f"fixed {k}", f"Diagnostic (fixed_grid): k = {k} held for every season."
                         + (" Today's value: the control." if k == TODAY else ""), primary=False)
        for d in ("cells", "six_season_only"):
            reg.register(IDEA, d, f"Diagnostic of {IDEA}: {d} (as the primary's spec defines it).", primary=False)
    for k in ROUND2:
        if reg.entry(IDEA, f"fixed {k}") is None:
            reg.register(IDEA, f"fixed {k}", f"Round 2 (the first read's pick, 1, is the grid's edge: extended): k = {k} "
                         "held for every season; it joins the nested pick's grid. 0 = nobody counts as recent (the "
                         "lower bound).", primary=False)
    if sys.argv[1:2] == ["score"]:
        score()
