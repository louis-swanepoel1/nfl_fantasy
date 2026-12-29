"""Derivation job 8, task 2, idea sim_budget (research only; standard library).

    python3 scripts/dev/smallbars/sim_budget.py run <pad> <week> [--procs 3] [--teams 1,2]   # one replayed week
    python3 scripts/dev/smallbars/sim_budget.py score <pad> [--record "<verdict>"]          # every week run so far

waivers.IMPORTANCE_ROWS 20, QUICK_SIMS 50, QUICK_ROWS 60 are compute budgets, judged on decision flips against
the all-rows full simulation, never on accuracy. `run` gathers one pre-kickoff replay of a week (build_board.gather,
the cache as it is), builds every team's board once to catch the arguments of waivers.build, then calls
waivers.build again per arm with the module constants patched in this process (waivers.py is never edited):
  ref      every row gets the full simulation (both cuts off), at 3 simulation seeds (bid_value.SEED 11, 12, 13);
           seed 11 is run twice: the reference against itself must flip 0;
  arms     one budget moved at a time over the registered grid, plus the cheapest corner, all at seed 11.
A flip, a team-week: the plan's QB/RB/WR/TE claim differs; a row among the 10 shown differs; a shown row's bid
class differs; a shown row's bid differs by more than $1. The noise floor is the same flips between the three
reference seeds. Rosters, free agents and FAAB are today's in every replayed week (the replay
changes the week and its numbers, not who is on a team; build_board.gather's replay has no waiver inputs, so
they are added from the cache), said in the report. Writes <pad>/out/sim_budget_wk<N>.json. Nothing live is written.
"""
from __future__ import annotations

import copy
import json
import math
import multiprocessing as mp
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

REG = ROOT / "reports" / "registry" / "derive_small_bars_20261229.jsonl"
TODAY = (20, 50, 60)
BIG = 10 ** 6
ARMS = ([("today", TODAY)]
        + [(f"IR{v}", (v, 50, max(60, v))) for v in (10, 15, 30, 40, 60)]
        + [(f"QS{v}", (20, v, 60)) for v in (10, 25, 100, 150)]
        + [(f"QR{v}", (20, 50, v)) for v in (30, 90, 120)]
        + [("cheapest", (10, 10, 30))])
SEEDS = (11, 12, 13)
CAUGHT = {}


class _Caught(Exception):
    pass


def view(out):
    import waivers as WV
    rows = out.get("targets") or []
    return {"plan": WV.plan_claim_id(out.get("plan")),
            "shown": [r["player_id"] for r in rows],
            "cls": {r["player_id"]: (r.get("importance") or {}).get("class") for r in rows},
            "bid": {r["player_id"]: (r.get("bid") or {}).get("suggested") for r in rows}}


def one(rid):
    import bid_value as BV
    import waivers as WV
    args = CAUGHT[rid]
    calls = {}
    orig = BV.importance

    def counted(*a, **k):
        s = k.get("sims", BV.N_SIMS)
        calls[s] = calls.get(s, 0) + 1
        return orig(*a, **k)
    BV.importance = counted
    res = {}

    def go(name, budget, seed):
        WV.IMPORTANCE_ROWS, WV.QUICK_SIMS, WV.QUICK_ROWS = budget
        BV.SEED = seed
        calls.clear()
        ctx, km, dm, players, starters, inp = args
        inp2 = copy.copy(inp)
        inp2.warnings = []
        t = time.monotonic()
        try:
            out = WV.build(ctx, km, dm, copy.deepcopy(players), set(starters), inp2)
            v = view(out)
        except Exception as e:  # noqa: BLE001
            v = {"error": f"{type(e).__name__}: {e}"}
        res[name] = v | {"seconds": round(time.monotonic() - t, 2), "calls": {str(k): n for k, n in calls.items()}}
    for s in SEEDS:
        go(f"ref{s}", (BIG, 50, BIG), s)
    go("ref11_again", (BIG, 50, BIG), 11)
    for name, b in ARMS:
        go(name, b, 11)
    return rid, res


def run(pad: Path, week: int, procs: int, teams):
    import build_board as BB
    import league_boards as LB
    import waivers as WV
    from model import Ctx
    t0 = time.monotonic()
    inp = BB.gather(replay=week)
    # A replay carries no waiver inputs (build_board.gather skips them): they are added here from the cache, as
    # the live build reads them: today's rosters, users, transactions and claim history; no live signals.
    f = BB.Fetcher()
    lid = inp.league["league_id"]
    rosters = f.sleeper(f"/league/{lid}/rosters")
    claims, tx = BB.league_claims(f, lid, inp.season)
    inp.waiver = {"rosters": rosters, "users": list(inp.users), "transactions": tx, "history": claims}
    inp.rosters = rosters
    if getattr(inp, "signals", None) is None:
        inp.signals = {}
    inp.all_teams = True
    ctx = Ctx(inp)
    users = {u["user_id"]: u for u in (inp.users or (inp.waiver or {}).get("users") or [])}
    real = WV.build
    cur = {}

    def catch(ctx_, km, dm, players, starters, inp_):
        CAUGHT[cur["rid"]] = (ctx_, km, dm, copy.deepcopy(players), set(starters), inp_)
        raise _Caught()
    for r in LB.rosters_of(inp):
        rid = r["roster_id"]
        if teams and rid not in teams:
            continue
        cur["rid"] = rid
        WV.build = catch
        try:
            BB.board_with_clock(LB.team_inputs(inp, r, users, [], None), ctx)
        except Exception as e:  # noqa: BLE001
            print(f"roster {rid}: board failed ({type(e).__name__}: {e})", flush=True)
        finally:
            WV.build = real
        print(f"week {week} roster {rid}: caught {rid in CAUGHT} at {time.monotonic() - t0:.0f}s", flush=True)
    with mp.get_context("fork").Pool(procs) as pool:
        out = dict(pool.imap_unordered(one, sorted(CAUGHT)))
    (pad / "out").mkdir(exist_ok=True)
    (pad / "out" / f"sim_budget_wk{week}.json").write_text(json.dumps({"week": week, "teams": {str(k): v for k, v in out.items()}}, indent=1))
    print(f"week {week}: {len(out)} team-weeks in {time.monotonic() - t0:.0f}s")


def flips(a, b):
    """The four flips of view a against the reference view b."""
    both = [p for p in b["shown"] if p in a["shown"]]
    f = {"plan": a["plan"] != b["plan"], "shown": set(a["shown"]) != set(b["shown"]),
         "class": any(a["cls"][p] != b["cls"][p] for p in both),
         "bid": any(abs((a["bid"][p] or 0) - (b["bid"][p] or 0)) > 1 for p in both)}
    f["any"] = any(f.values())
    f["rows_swapped"] = len(set(b["shown"]) - set(a["shown"]))
    return f


def rate(xs):
    n = len(xs)
    p = sum(xs) / n if n else 0.0
    return p, (math.sqrt(p * (1 - p) / n) if n else 0.0)


def score(pad: Path, record):
    units = []
    for f in sorted((pad / "out").glob("sim_budget_wk*.json")):
        d = json.loads(f.read_text())
        for rid, res in d["teams"].items():
            if any("error" in v for v in res.values()):
                print(f"week {d['week']} roster {rid}: skipped,", next(v["error"] for v in res.values() if "error" in v))
                continue
            units.append((d["week"], int(rid), res))
    n = len(units)
    weeks = sorted({u[0] for u in units})
    print(f"team-weeks {n} (weeks {weeks}){' : THIN, under 36' if n < 36 else ''}")
    kinds = ("any", "plan", "shown", "class", "bid")
    again = [flips(r["ref11_again"], r["ref11"]) for _, _, r in units]
    assert not any(f["any"] for f in again), "the reference against itself must flip 0"
    print("reference against itself: 0 flips in", n, "team-weeks")
    floor_pairs = [flips(r[a], r[b]) for _, _, r in units for a, b in (("ref12", "ref11"), ("ref13", "ref11"), ("ref13", "ref12"))]
    floor = {k: rate([f[k] for f in floor_pairs]) for k in kinds}
    # SE of the floor over team-weeks (3 seed pairs a unit are not independent): mean of the unit's pair rate
    per_unit = [statistics.mean(flips(r[a], r[b])["any"] for a, b in (("ref12", "ref11"), ("ref13", "ref11"), ("ref13", "ref12"))) for _, _, r in units]
    floor_se = statistics.stdev(per_unit) / math.sqrt(n) if n > 1 else 0.0
    bar = floor["any"][0] + floor_se
    rows_all = [sum(r["ref11"]["calls"].values()) for _, _, r in units]
    print(f"rows a team-week (full-simulation calls of the reference): median {statistics.median(rows_all):.0f}, "
          f"min {min(rows_all)}, max {max(rows_all)}; over 20: {sum(x > 20 for x in rows_all)}, over 60: {sum(x > 60 for x in rows_all)}")
    print(f"noise floor (3 seed pairs a team-week): any {floor['any'][0]:.3f} +/- {floor_se:.3f}; "
          + ", ".join(f"{k} {floor[k][0]:.3f}" for k in kinds[1:]) + f"; bar = floor + 1 SE = {bar:.3f}")
    table = {}
    print("arm        (IR, QS, QR)      any    plan  shown  class  bid   rows swapped  seconds  within bar")
    # ref11 is each worker's first build (warm caches inflate it): the reference's time is ref12 / ref13's
    ref_sec = statistics.mean((r["ref12"]["seconds"] + r["ref13"]["seconds"]) / 2 for _, _, r in units)
    ref_draws = statistics.mean(sum(int(k) * v for k, v in r["ref12"]["calls"].items()) for _, _, r in units)
    print(f"reference draws a team-week {ref_draws:,.0f}")
    for name, b in ARMS:
        fl = [flips(r[name], r["ref11"]) for _, _, r in units]
        rt = {k: rate([f[k] for f in fl]) for k in kinds}
        sec = statistics.mean(r[name]["seconds"] for _, _, r in units)
        draws = statistics.mean(sum(int(k) * v for k, v in r[name]["calls"].items()) for _, _, r in units)
        table[name] = {"budget": b, **{k: round(rt[k][0], 4) for k in kinds}, "any_se": round(rt["any"][1], 4),
                       "rows_swapped": sum(f["rows_swapped"] for f in fl), "seconds": round(sec, 2),
                       "draws": round(draws),
                       "within_bar": rt["any"][0] <= bar + 1e-12}
        print(f"{name:<10} {str(b):<16} " + "  ".join(f"{rt[k][0]:.3f}" for k in kinds)
              + f"   {table[name]['rows_swapped']:>4}        {sec:6.2f}   {table[name]['within_bar']}  draws {draws:,.0f}")
    print(f"reference (all rows, full simulation): {ref_sec:.2f} s a team-week")
    ok = [k for k, v in table.items() if v["within_bar"]]
    cheapest = min(ok, key=lambda k: (table[k]["draws"], table[k]["seconds"])) if ok else None   # cost = simulation draws
    print("within the bar:", ok, "; cheapest of them:", cheapest)
    res = {"team_weeks": n, "weeks": weeks, "thin": n < 36, "reference_self_flips": 0, "seeds": 3,
           "floor": {k: round(v[0], 4) for k, v in floor.items()}, "floor_se": round(floor_se, 4), "bar": round(bar, 4),
           "rows": {"median": statistics.median(rows_all), "min": min(rows_all), "max": max(rows_all),
                    "over_20": sum(x > 20 for x in rows_all), "over_60": sum(x > 60 for x in rows_all)},
           "arms": table, "reference_seconds": round(ref_sec, 2), "reference_draws": round(ref_draws), "within_bar": ok, "cheapest_within_bar": cheapest}
    (pad / "out" / "sim_budget.json").write_text(json.dumps(res, indent=1))
    if record:
        import protocol
        protocol.Registry(REG).record("sim_budget", "decision_flips", res | {"verdict": record})
        print("recorded")


if __name__ == "__main__":
    pad = Path(sys.argv[2])
    if sys.argv[1] == "run":
        procs = int(sys.argv[sys.argv.index("--procs") + 1]) if "--procs" in sys.argv else 3
        teams = {int(x) for x in sys.argv[sys.argv.index("--teams") + 1].split(",")} if "--teams" in sys.argv else None
        run(pad, int(sys.argv[3]), procs, teams)
    else:
        score(pad, sys.argv[sys.argv.index("--record") + 1] if "--record" in sys.argv else None)
