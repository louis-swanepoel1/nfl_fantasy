"""Stage 9 of reports/constants_inventory.md: PLAYOFF_WEIGHT 1.5 (model.py, bid_value.py, trades.py).

Research only (numpy; never imported at runtime). What a point of expected score in a playoff week
(15-17) is worth to the owner's goals against a point in a regular week still to play, seen from each
regular-season decision week of this league's 2023-26, point-in-time (Stage 4's replay cases and its
numpy copy of league_sim.simulate: reseeded six-team bracket, toilet bowl, median game).

    python scripts/dev/stage9/weight.py register
    python scripts/dev/stage9/weight.py run   <stage4 scratch> <out dir> [delta] [draws]
    python scripts/dev/stage9/weight.py score <out dir>
"""
from __future__ import annotations

import json
import pickle
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "dev" / "stage4"))

import league_sim as LS  # noqa: E402
import odds as S4  # noqa: E402
import protocol  # noqa: E402
import stakes  # noqa: E402

REG = ROOT / "reports" / "registry" / "stage9_playoff_weight.jsonl"
IDEA = "playoff_weight"
TAU, BLEND = LS.TAU, LS.BLEND
DELTA, N = 3.0, 20000
PRIMARY_WEEKS = range(6, 14)          # decision weeks 6-13
CONTENDER, OUT = 0.8, 0.2             # playoff odds at the decision week
TODAY = 1.5


def register():
    r = protocol.Registry(REG)
    r.register(IDEA, "flat_ratio", primary=True, spec=(
        "PLAYOFF_WEIGHT as the flat constant model.ros and trades.week_weight use. U'(team, week) = the owner's "
        "goals (config.json: playoffs x d playoff odds + title x d title odds + avoid_last x d not-last odds) per "
        "expected point added to that team in that one week: finite difference, +3 points, common random numbers, "
        "20000 draws, Stage 4's numpy copy of league_sim.simulate at TAU 48, BLEND 0.5 on Stage 4's point-in-time "
        "cases (this league 2023-26, as-of weeks 1-14). Derived weight R = sum over team-cases of the mean U' over "
        "Weeks 15-17 / sum of the mean U' over the regular weeks still to play (the decision week included). "
        "Primary: decision weeks 6-13, all 12 teams equally (every team has a board). Interval: bootstrap over the "
        "48 team-seasons, 68% and 95%. Verdict fixed now: 1.5 'measured, stands' if inside the 95% interval; else "
        "the derived value is wired OFF behind a switch and goes to the owner. No walk-forward pick: nothing is "
        "fitted on outcomes, the weight is a property of the simulator (measured in Stage 4) and the league rules."))
    r.register(IDEA, "bid_form", primary=False, spec=(
        "bid_value.week_weights' regular-season form, weight = c x P(playoffs): c = sum of playoff-week U' / "
        "sum of P(playoffs) x regular-week U', same cases and interval; today's c is 1.5."))
    r.register(IDEA, "by_standing", primary=False, spec=(
        "R by standing at the decision week: contender (playoff odds 0.8+), bubble (0.2-0.8), out (under 0.2); "
        "by decision week 1-14; by playoff week 15, 16, 17 each; by season; title and last-place parts apart."))
    r.register(IDEA, "per_team", primary=False, spec=(
        "Is one constant a fair summary: each team-case's own playoff share phi = po / (po + reg) (per-week means; "
        "1.5 is phi 0.6) and the mean absolute error in phi of four forms: flat 1.5, flat R, c x P(playoffs) at "
        "1.5 and at the derived c, and a stakes-style form title x P(title game that week) + avoid_last x "
        "P(last-place game that week) scaled by one constant. Describes; builds nothing."))
    r.register(IDEA, "delta6", primary=False, spec="Sensitivity: the same at +6 points (and +1 if time allows).")
    r.register(IDEA, "decisions", primary=False, spec=(
        "Saved regular-season boards (owner's and the 12 team boards where kept): rest-of-season order of waiver "
        "rows and drop candidates recomputed with the derived weight in place of 1.5; count changed top add, top "
        "three and cheapest drop."))
    print("registered", REG)


def run(scratch: Path, out: Path, delta: float = DELTA, n: int = N):
    import numpy as np
    cases = pickle.load((scratch / "cases.pkl").open("rb"))
    g = stakes.config_goals()
    rows = []
    t0 = time.time()
    for c in cases:
        teams = c["teams"]
        T = len(teams)
        ix = {t: i for i, t in enumerate(teams)}
        median = bool(c["settings"].get("league_average_match"))
        Z = S4.draws(np, c, n)
        d = LS.blend_form(teams, c["results"], c["dists"], BLEND)
        w0, pf0 = LS.standings(c["results"], teams, median)
        off = TAU * Z["off"]
        col = lambda w, j: np.array([d[w][t][j] for t in teams])[:, None]   # noqa: E731

        def week_wins(sc, pairs):
            w = np.zeros((T, n))
            for a, b in pairs:
                res = (sc[ix[a]] > sc[ix[b]]).astype(float)
                w[ix[a]] += res
                w[ix[b]] += 1.0 - res
            if median:
                w += sc > np.median(sc, axis=0)[None, :]
            return w
        scs = [col(wk["week"], 0) + col(wk["week"], 1) * Z["wk"][k] + off for k, wk in enumerate(c["remaining"])]
        wks = [week_wins(sc, wk["pairs"]) for sc, wk in zip(scs, c["remaining"])]
        wins = np.array([w0[t] for t in teams], dtype=float)[:, None] + sum(wks)
        pf = np.array([pf0[t] for t in teams], dtype=float)[:, None] + sum(scs)
        S = np.stack([col(15 + r, 0) + off + col(15 + r, 1) * Z["po"][r] for r in range(3)])

        def odds(wins, pf, S):
            order = np.argsort(-(wins * 1e5 + pf), axis=0, kind="stable")
            champ = S4._bracket(np, order[:6], S)
            loser = S4._bracket(np, order[6:][::-1], -S)
            made = np.zeros(T)
            for k in range(6):
                made += np.bincount(order[k], minlength=T)
            return np.stack([made / n, np.bincount(champ, minlength=T) / n, np.bincount(loser, minlength=T) / n]), order
        base, order = odds(wins, pf, S)
        # who plays a game that decides a goal each playoff week (base draws): title path and last-place path
        seed_of = np.zeros((T, n), dtype=int)
        for k in range(T):
            seed_of[order[k], np.arange(n)] = k
        for t in teams:
            i = ix[t]
            rec = {"season": c["season"], "week": c["week"], "team": t,
                   "p": [float(x) for x in base[:, i]], "reg": {}, "po": {},
                   "seed": [float((seed_of[i] == k).mean()) for k in range(T)]}
            for k, wk in enumerate(c["remaining"]):
                sc = scs[k].copy()
                sc[i] += delta
                pf2 = pf.copy()
                pf2[i] += delta
                o, _ = odds(wins - wks[k] + week_wins(sc, wk["pairs"]), pf2, S)
                rec["reg"][wk["week"]] = [float(x) for x in (o[:, i] - base[:, i]) / delta]
            for r in range(3):
                S2 = S.copy()
                S2[r, i] += delta
                o, _ = odds(wins, pf, S2)
                rec["po"][15 + r] = [float(x) for x in (o[:, i] - base[:, i]) / delta]
            rows.append(rec)
        print(c["season"], c["week"], f"{time.time() - t0:.0f}s", flush=True)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"rows_d{delta:g}.json").write_text(json.dumps({"goals": g, "delta": delta, "n": n, "rows": rows}))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "register":
        register()
    elif cmd == "run":
        run(Path(sys.argv[2]), Path(sys.argv[3]), *(float(sys.argv[4]),) if len(sys.argv) > 4 else (),
            **({"n": int(sys.argv[5])} if len(sys.argv) > 5 else {}))
