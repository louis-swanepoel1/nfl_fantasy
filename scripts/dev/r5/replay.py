"""Redo R5 (reports/redo_r5_team_weight.md): the per-team, per-week weight, replayed.

Research only (numpy; never imported at runtime). The weight is what one more expected point in week w does to
a team's goals (config.json: playoffs, title, avoid last), seen from decision week d, from the league
simulation: w(team, week) = U'(team, week) / U'(team, d). Replay: this league 2023-26, decision weeks 6-17,
all 12 teams, point-in-time (Stage 4's cases for weeks 1-14; the same prep for weeks 15-17).

    python scripts/dev/r5/replay.py register
    python scripts/dev/r5/replay.py prep   <stage4 scratch> <out>     # cases for weeks 15-17 + player data
    python scripts/dev/r5/replay.py run    <stage4 scratch> <out>     # weights, moves, judges -> rows.json
    python scripts/dev/r5/replay.py tables <out>                      # every table in the report

Reads the shared .cache only (no network: every Sleeper file is read with max_age 1e12).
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

import league_backtest as LB  # noqa: E402
import league_sim as LS  # noqa: E402
import lineup as LU  # noqa: E402
import protocol  # noqa: E402
import sim  # noqa: E402
import sim_fit as SF  # noqa: E402
import stakes  # noqa: E402

REG = ROOT / "reports" / "registry" / "redo_r5_team_weight.jsonl"
IDEA = "team_week_weight"
SEASONS = [2023, 2024, 2025, 2026]
LEAGUE_2026 = "1313900125680054272"
TAU, BLEND = LS.TAU, LS.BLEND
DELTA, N = 3.0, 20000
WEEKS = range(6, 18)
LAST = 17
PO = (15, 16, 17)
TODAY, FLAT = 1.5, 0.97
POOL = 5                       # free agents a position by projection, and by this week's value


def register():
    r = protocol.Registry(REG)
    r.register(IDEA, "per_team_sim_goals", primary=True, spec=(
        "Per-team weight c: W(team, week) = max(0, U'(team, week)), U' = the owner's goals (config.json) per "
        "expected point added to that team in that one week, finite difference +3, common random numbers, 20000 "
        "draws, the numpy copy of league_sim.simulate (Stage 4's, TAU 48, BLEND 0.5) extended to decision weeks "
        "15-17 (played playoff rounds fixed at their scores). Decisions: this league 2023-26, weeks 6-17 (2026: "
        "6-14), every team: the best add+drop pair by sum_w W_w x lineup gain_w (point-in-time projections held "
        "flat, byes from the schedule, free agents = unrostered players with a row; top 5 a position). Control a "
        "= today's waiver form (regular weeks 1, Weeks 15-17 at 1.5 x playoff chance; in playoff weeks 1.5 x "
        "bracket share). b = flat 0.97 in regular-season decisions (playoff weeks as a). Objective J2: the "
        "simulated goals (same simulator, same draws) with the pick's REALISED weekly lineup-point change "
        "(lineups set each week on that week's point-in-time numbers, scored on actual points) added to the "
        "team's weekly mean, minus the same for the control's pick; mean over all team-decisions (no change = "
        "0). SE: bootstrap over team-seasons. Sound path: pooled z, 2026 z and targeted rows (teams under 20% "
        "or over 80% playoff odds, and playoff-week decisions) z all >= -1. J2 shares its simulator with c, so "
        "it tests the linear weight and the projections, not the simulator; J1 below is the check without it."))
    r.register(IDEA, "flat_derived", primary=False, spec="b against a on the same objective (J2) and J1.")
    r.register(IDEA, "flat_today", primary=False, spec=(
        "a': the flat 1.5 form (model.ros, trades) as a ranking weight, against a, same objectives."))
    r.register(IDEA, "realised_outcome", primary=False, spec=(
        "J1: the season replayed on actual scores with the pick's realised weekly change added to the team's "
        "score: playoffs made, title, last place (2026: playoffs only), goals weighted. Unbiased, very noisy."))
    r.register(IDEA, "projected_goal", primary=False, spec=(
        "J3: as J2 with the pick's PROJECTED weekly gains: the exact simulated goal value of each scheme's "
        "pick, so the regret of a linear weight and of today's forms against it."))
    r.register(IDEA, "changed", primary=False, spec=(
        "Changed top add+drop, top add, top drop per team-decision, a vs b vs c; the implied bid ratio "
        "(weighted points a week of a's pick under c / under a)."))
    r.register(IDEA, "card_week", primary=False, spec=(
        "ADDED after a 3-case smoke run of the primary (2025 Weeks 10, 15, 16; no pooled score seen): weight n = "
        "the same U' with the decision week drawn as the matchup card draws it (Stage 4's card_now: no strength "
        "offset and no form blend in week d). Reason: with the offset in every week the simulator's later "
        "playoff rounds are closer games than this week's, which the smoke run showed. Judges J2n and J3n are J2 "
        "and J3 on that simulator. Never adoptable from this run."))
    r.register(IDEA, "cheap", primary=False, spec=(
        "The cheap form: stakes.week_values on league_sim.simulate's own swing blocks (views = every team) "
        "against the exact U', rank correlation of weights and share of same picks; build time per board."))
    print("registered", REG)


# ---------------------------------------------------------------------------
# prep
# ---------------------------------------------------------------------------
def prep(s4: Path, out: Path):
    SF.LEAGUES[2026] = LEAGUE_2026
    raw = SF.load_rows()
    proj = json.loads((s4 / "proj.json").read_text())
    rows = SF.attach(raw, proj)
    pr = SF.pairs(SF.normal_scores(rows), SF.opponents())
    params0 = sim.load_params()
    scoring = SF.sim_scoring()
    cases, data = [], {}
    for season in SEASONS:
        lid = SF.LEAGUES[season]
        league = SF.sleeper_json(f"/league/{lid}", f"league_{lid}", max_age=1e12)
        mw = {}
        for w in range(1, 18):
            if (SF.CACHE / f"sim_matchups_{season}_{w}.json").exists():
                mw[w] = SF.sleeper_json(f"/league/{lid}/matchups/{w}", f"matchups_{season}_{w}", max_age=1e12)
        idx = LB.player_index(raw, proj, season)
        byes, opp = LB.schedule_info(season)
        slots = LU.starting_slots(league["roster_positions"])
        actual = {}
        for r in raw:
            if r["season"] == season and r.get("sleeper_id") and r.get("actual") is not None:
                actual.setdefault(r["week"], {})[r["sleeper_id"]] = float(r["actual"] or 0.0)
        data[season] = {"idx": {w: dict(v) for w, v in idx.items()}, "byes": {t: set(v) for t, v in byes.items()},
                        "slots": slots, "actual": actual, "settings": league["settings"],
                        "mw": {w: {m["roster_id"]: {"players": list(m.get("players") or []),
                                                    "points": float(m.get("points") or 0.0),
                                                    "mid": m.get("matchup_id")} for m in ms} for w, ms in mw.items()}}
        if not all(w in mw for w in PO):
            continue
        results, _ = LS.schedule_from_matchups({w: mw[w] for w in range(1, 15)}, 15, 14)
        for week in PO:
            params = sim.fit(rows, season, week)
            params.update(spread=params0.get("spread", {}), lineup_dnp_factor=params0.get("lineup_dnp_factor", 1.0),
                          corr=dict(SF.corr_fit(pr, season, week)))
            sl = LB.sleeper_week(season, week, scoring)
            dists = {}
            for m in mw[week]:
                players = LB.roster_players(m.get("players"), week, idx, sl)
                for w in PO:
                    dists.setdefault(w, {})[m["roster_id"]] = LS.team_dist(
                        players, slots, w, byes, week, params, opp.get(w) if w == week else None)
            cases.append({"season": season, "week": week, "teams": [m["roster_id"] for m in mw[week]],
                          "results": results, "remaining": [], "dists": dists, "settings": league["settings"]})
            print(season, week, flush=True)
    out.mkdir(parents=True, exist_ok=True)
    pickle.dump(cases, (out / "cases_po.pkl").open("wb"))
    pickle.dump(data, (out / "data.pkl").open("wb"))


# ---------------------------------------------------------------------------
# the simulator: Stage 4's numpy copy of league_sim.simulate, with who plays each round and decided rounds
# ---------------------------------------------------------------------------
def bracket(np, seeds, S, T):
    """seeds [6, n] (seed order), S [3, T, n]. -> (winner [n], P(play round r) per team [3, T])."""
    n = seeds.shape[1]
    ar = np.arange(n)
    play = lambda r, a, b: np.where(S[r, a, ar] >= S[r, b, ar], a, b)   # noqa: E731
    w36, w45 = play(0, seeds[2], seeds[5]), play(0, seeds[3], seeds[4])
    hi36 = w36 == seeds[2]
    third, fourth = np.where(hi36, w36, w45), np.where(hi36, w45, w36)
    a, b = play(1, seeds[0], fourth), play(1, seeds[1], third)
    champ = play(2, a, b)
    parts = [(seeds[2], seeds[3], seeds[4], seeds[5]), (seeds[0], seeds[1], third, fourth), (a, b)]
    p = np.stack([sum(np.bincount(x, minlength=T) for x in ps) / n for ps in parts])
    return champ, p


class State:
    """One (season, decision week): the draws, and the goals of every team with points added to one team."""

    def __init__(self, np, case, po_actual: dict, n: int = N, real: dict | None = None, card: bool = False):
        self.np, self.n, self.d = np, n, case["week"]
        teams = self.teams = case["teams"]
        T = self.T = len(teams)
        ix = self.ix = {t: i for i, t in enumerate(teams)}
        self.median = bool(case["settings"].get("league_average_match"))
        w0, pf0 = LS.standings(case["results"], teams, self.median)
        self.wins0 = np.array([w0[t] for t in teams], dtype=float)[:, None]
        self.pf0 = np.array([pf0[t] for t in teams], dtype=float)[:, None]
        self.pairs = [[(ix[a], ix[b]) for a, b in wk["pairs"]] for wk in case["remaining"]]
        self.regweeks = [wk["week"] for wk in case["remaining"]]
        if real is not None:              # every week at its actual score: one deterministic "draw"
            self.scs = [np.array([real[w][t] for t in teams], dtype=float)[:, None] for w in self.regweeks]
            self.S = (np.stack([np.array([real[w][t] for t in teams], dtype=float)[:, None] for w in PO])
                      if all(w in real for w in PO) else None)
        else:
            rng = np.random.default_rng(case["season"] * 100 + case["week"])
            Z = {"off": rng.standard_normal((T, n)), "wk": rng.standard_normal((len(self.pairs), T, n)),
                 "po": rng.standard_normal((3, T, n))}
            d = LS.blend_form(teams, case["results"], case["dists"], BLEND)
            off = TAU * Z["off"]
            d0 = case["dists"]
            # card: the decision week as the matchup card draws it (Stage 4's card_now: no offset, no form blend)
            col = lambda w, j: np.array([(d0 if card and w == self.d else d)[w][t][j] for t in teams])[:, None]  # noqa: E731
            offw = lambda w: 0.0 if card and w == self.d else off   # noqa: E731
            self.scs = [col(w, 0) + col(w, 1) * Z["wk"][k] + offw(w) for k, w in enumerate(self.regweeks)]
            S = []
            for r, w in enumerate(PO):
                if w < self.d:            # a played round stands at its scores
                    S.append(np.tile(np.array([po_actual[w][t] for t in teams], dtype=float)[:, None], (1, n)))
                else:
                    S.append(col(w, 0) + offw(w) + col(w, 1) * Z["po"][r])
            self.S = np.stack(S)
        self.wks = [self.week_wins(sc, k) for k, sc in enumerate(self.scs)]
        m = 1 if real is not None else n
        self.wins = self.wins0 + (sum(self.wks) if self.wks else 0.0) + np.zeros((T, m))
        self.pf = self.pf0 + (sum(self.scs) if self.scs else 0.0) + np.zeros((T, m))

    def week_wins(self, sc, k):
        np = self.np
        w = np.zeros(sc.shape)
        for a, b in self.pairs[k]:
            res = (sc[a] > sc[b]).astype(float)
            w[a] += res
            w[b] += 1.0 - res
        if self.median:
            w += sc > np.median(sc, axis=0)[None, :]
        return w

    def run(self, i=None, deltas=None):
        """-> (odds [3, T]: made, title, last; play [2, 3, T]: P(title-path game), P(last-place-path game))."""
        np = self.np
        wins, pf, S = self.wins, self.pf, self.S
        for k, w in enumerate(self.regweeks):
            x = (deltas or {}).get(w)
            if x:
                sc = self.scs[k].copy()
                sc[i] += x
                wins = wins - self.wks[k] + self.week_wins(sc, k)
                pf = pf.copy()
                pf[i] += x
        m = wins.shape[1]
        order = np.argsort(-(wins * 1e5 + pf), axis=0, kind="stable")
        made = sum(np.bincount(order[k], minlength=self.T) for k in range(6)) / m
        if S is None:
            return np.stack([made, made * np.nan, made * np.nan]), None
        if any((deltas or {}).get(w) for w in PO if w >= self.d):
            S = S.copy()
            for r, w in enumerate(PO):
                if w >= self.d and deltas.get(w):
                    S[r, i] += deltas[w]
        champ, pc = bracket(np, order[:6], S, self.T)
        last, pl = bracket(np, order[6:][::-1], -S, self.T)
        return np.stack([made, np.bincount(champ, minlength=self.T) / m,
                         np.bincount(last, minlength=self.T) / m]), np.stack([pc, pl])


def goal(g, odds, i):
    v = g["playoffs"] * odds[0, i]
    if odds[1, i] == odds[1, i]:
        v += g["title"] * odds[1, i] - g["avoid_last"] * odds[2, i]
    return float(v)


# ---------------------------------------------------------------------------
# moves: point-in-time values, lineups, the best add+drop under a weight
# ---------------------------------------------------------------------------
def view(sd, pid, w):
    """(pos, team, value if he plays, chance) as known before week w, or None."""
    p = sd["idx"].get(w, {}).get(pid)
    if p is not None:
        return p["pos"], p["team"], float(p["proj"] or 0.0), float(p.get("p_play", 1.0) or 0.0)
    prev = next((sd["idx"][x][pid] for x in range(w - 1, max(w - 4, 0), -1) if pid in sd["idx"].get(x, {})), None)
    if prev is None:
        return None
    bye = w in sd["byes"].get(prev["team"], ())
    return prev["pos"], prev["team"], float(prev["proj"] or 0.0), 1.0 if bye else 0.0


def horizon(sd, pid, d):
    v = view(sd, pid, d)
    if v is None:
        return None
    pos, team, pj, pp = v
    byes = sd["byes"].get(team, ())
    return pos, [0.0 if w in byes else pj * pp if w == d else pj * (1.0 if pp >= 0.5 else pp)
                 for w in range(d, LAST + 1)]


def now_value(sd, pid, w):
    v = view(sd, pid, w)
    if v is None or w in sd["byes"].get(v[1], ()):
        return None
    return v[0], v[2] * v[3]


def total(slots, pos, vals):
    keep = [j for j, v in enumerate(vals) if v > 0]
    return LU.pick_total(slots, [pos[j] for j in keep], [vals[j] for j in keep])[0]


def realised(sd, roster, w):
    """The frozen roster's actual points in week w, the lineup set on that week's point-in-time numbers."""
    ps = [(pid, now_value(sd, pid, w)) for pid in roster]
    ps = [(pid, v) for pid, v in ps if v is not None and v[1] > 0]
    _, picks = LU.pick_total(sd["slots"], [v[0] for _, v in ps], [v[1] for _, v in ps])
    act = sd["actual"].get(w, {})
    return sum(act.get(ps[j][0], 0.0) for j in picks if j >= 0)


def moves(sd, d, team):
    """Every add+drop pair's lineup gain by week: (pairs [(add, drop)], gains [pairs, weeks])."""
    mw = sd["mw"][d]
    roster = [p for p in mw[team]["players"]]
    owned = {p for m in mw.values() for p in m["players"]}
    H = {pid: horizon(sd, pid, d) for pid in roster}
    R = [pid for pid in roster if H[pid] is not None]
    weeks = list(range(d, LAST + 1))
    slots = sd["slots"]
    okpos = {p for s in slots for p in LU.eligible(s)}
    fa = {}
    for w in (d, d - 1):
        for pid, p in sd["idx"].get(w, {}).items():
            if pid not in owned and pid not in fa and p["pos"] in okpos:
                h = horizon(sd, pid, d)
                if h is not None and max(h[1]) > 0:
                    fa[pid] = h
    pool = set()
    for pos in okpos:
        c = [pid for pid, h in fa.items() if h[0] == pos]
        pool.update(sorted(c, key=lambda x: (-max(fa[x][1]), x))[:POOL])
        pool.update(sorted(c, key=lambda x: (-fa[x][1][0], x))[:POOL])
    pool = sorted(pool)
    base = [total(slots, [H[p][0] for p in R], [H[p][1][k] for p in R]) for k in range(len(weeks))]
    pairs, gains = [], []
    for a in pool:
        for b in R:
            keep = [p for p in R if p != b]
            pos = [H[p][0] for p in keep] + [fa[a][0]]
            g = [total(slots, pos, [H[p][1][k] for p in keep] + [fa[a][1][k]]) - base[k] for k in range(len(weeks))]
            if max(g) > 1e-9:
                pairs.append((a, b))
                gains.append(g)
    return roster, weeks, pairs, gains


def best(np, G, W):
    if not len(G):
        return -1
    v = G @ np.array(W)
    j = int(np.argmax(v))
    return j if v[j] > 1e-9 else -1


# ---------------------------------------------------------------------------
# run
# ---------------------------------------------------------------------------
def one_case(args):
    import numpy as np
    case, sd, g = args
    season, d = case["season"], case["week"]
    t0 = time.time()
    po_actual = {w: {t: m["points"] for t, m in sd["mw"][w].items()} for w in PO if w in sd["mw"]}
    st = State(np, case, po_actual)
    base, play = st.run()
    sc_ = State(np, case, po_actual, card=True)
    cbase, _ = sc_.run()
    weeks = list(range(d, LAST + 1))
    # the season on actual scores (J1)
    real_pts = {w: {t: m["points"] for t, m in ms.items()} for w, ms in sd["mw"].items()}
    all_res = _full(sd)
    rcase = {**case, "results": [x for x in all_res if x["week"] < d],
             "remaining": [{"week": w, "pairs": next(x["pairs"] for x in all_res if x["week"] == w)}
                           for w in range(d, 15)]}
    rs = State(np, rcase, po_actual, real=real_pts)
    rbase, _ = rs.run()
    rows = []
    for t in case["teams"]:
        i = st.ix[t]
        U, Un, parts = [], [], []
        for w in weeks:
            o, _ = st.run(i, {w: DELTA})
            U.append((goal(g, o, i) - goal(g, base, i)) / DELTA)
            parts.append([float(x) for x in (o[:, i] - base[:, i]) / DELTA])
            o, _ = sc_.run(i, {w: DELTA})
            Un.append((goal(g, o, i) - goal(g, cbase, i)) / DELTA)
        pp = float(base[0, i])
        share = {w: g["title"] * float(play[0, w - 15, i]) + g["avoid_last"] * float(play[1, w - 15, i]) for w in PO}
        top = max(g.values())
        if d <= 14:
            Wa = [TODAY * pp if w in PO else 1.0 for w in weeks]
            Wf = [TODAY if w in PO else 1.0 for w in weeks]
            Wb = [FLAT if w in PO else 1.0 for w in weeks]
        else:
            Wa = [TODAY * min(1.0, share[w] / top) for w in weeks]
            Wf = Wb = Wa
        Wc = [max(0.0, u) for u in U]
        Wn = [max(0.0, u) for u in Un]
        roster, _, pairs, gains = moves(sd, d, t)
        G = np.array(gains) if gains else np.zeros((0, len(weeks)))
        pick = {k: best(np, G, W) for k, W in (("a", Wa), ("f", Wf), ("b", Wb), ("c", Wc), ("n", Wn))}
        ev = {}
        for j in sorted(set(pick.values())):
            if j < 0:
                ev[j] = {"J1": 0.0, "J2": 0.0, "J3": 0.0, "J2n": 0.0, "J3n": 0.0, "real": [], "proj": []}
                continue
            a, b = pairs[j]
            new = [p for p in roster if p != b] + [a]
            rd = {w: realised(sd, new, w) - realised(sd, roster, w) for w in weeks if w in sd["actual"]}
            o2, _ = st.run(i, rd)
            o3, _ = st.run(i, dict(zip(weeks, gains[j])))
            o1, _ = rs.run(i, rd)
            o2n, _ = sc_.run(i, rd)
            o3n, _ = sc_.run(i, dict(zip(weeks, gains[j])))
            ev[j] = {"J1": goal(g, o1, i) - goal(g, rbase, i), "J2": goal(g, o2, i) - goal(g, base, i),
                     "J3": goal(g, o3, i) - goal(g, base, i), "J2n": goal(g, o2n, i) - goal(g, cbase, i),
                     "J3n": goal(g, o3n, i) - goal(g, cbase, i), "real": [round(rd.get(w, 0.0), 2) for w in weeks],
                     "proj": [round(x, 2) for x in gains[j]]}
        den = lambda W: sum(W) or 1.0     # noqa: E731
        ja = pick["a"]
        rows.append({"season": season, "week": d, "team": t, "p": [float(x) for x in base[:, i]], "weeks": weeks,
                     "U": U, "Un": Un, "parts": parts, "share": share,
                     "W": {"a": Wa, "f": Wf, "b": Wb, "c": Wc, "n": Wn},
                     "play": [[float(play[b_, w - 15, i]) for w in PO] for b_ in (0, 1)],
                     "pick": {k: (list(pairs[j]) if j >= 0 else None) for k, j in pick.items()},
                     "ev": {k: ev[j] for k, j in pick.items()}, "npairs": len(pairs),
                     "bid": ([float(np.dot(G[ja], Wc)) / den(Wc), float(np.dot(G[ja], Wa)) / den(Wa),
                              float(np.dot(G[ja], Wn)) / den(Wn), float(np.dot(G[ja], Wb)) / den(Wb)]
                             if ja >= 0 else None)})
    print(season, d, f"{time.time() - t0:.0f}s", flush=True)
    return rows


_FULL = {}


def _full(sd):
    k = id(sd)
    if k not in _FULL:
        _FULL[k] = LS.schedule_from_matchups(
            {w: [{"roster_id": t, "matchup_id": m["mid"], "points": m["points"]} for t, m in sd["mw"][w].items()]
             for w in range(1, 15)}, 15, 14)[0]
    return _FULL[k]


def run(s4: Path, out: Path):
    import multiprocessing as mp
    cases = [c for c in pickle.load((s4 / "cases.pkl").open("rb")) if c["week"] in WEEKS]
    cases += pickle.load((out / "cases_po.pkl").open("rb"))
    data = pickle.load((out / "data.pkl").open("rb"))
    g = stakes.config_goals()
    with mp.Pool(4) as pool:
        res = pool.map(one_case, [(c, data[c["season"]], g) for c in cases], chunksize=1)
    (out / "rows.json").write_text(json.dumps({"goals": g, "rows": [r for rs in res for r in rs]}))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "register":
        register()
    elif cmd == "prep":
        prep(Path(sys.argv[2]), Path(sys.argv[3]))
    elif cmd == "run":
        run(Path(sys.argv[2]), Path(sys.argv[3]))
