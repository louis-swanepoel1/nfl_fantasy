"""Calib-season Part B: the season weights of three side fits, scored as registered
(reports/registry/calib_season_20261227.jsonl, idea side_fit_season_share, primary nested_decay).

  python scripts/dev/calibseason/side_fits.py sim --schemes today,d0.4,...   per-row pinball of sim.fit's range
  python scripts/dev/calibseason/side_fits.py keepers                        per-row |next-season points miss|
  python scripts/dev/calibseason/side_fits.py defabs                         the effects' own outcome loss (diagnostic)
  python scripts/dev/calibseason/side_fits.py score [--record]               R, nested path, verdicts, part_b

A scheme sets the fit's own copy of the table inside the harness (sim.SEASON_SHARE, keepers.SEASON_SHARE,
def_absences.DATA_POLICY) and restores it; no served module is edited. Scratch: .cache/calib_season/sideb/.
The helpers at the top are standard library (tests/test_calib_season.py runs them with numpy hidden).
Not read by any build."""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (str(ROOT / "scripts"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import rule as R  # noqa: E402

TODAY = [0.50, 0.20, 0.12, 0.08, 0.05, 0.03, 0.02]      # model.SEASON_SHARE; each fit's own copy is asserted equal
GRID = [0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
EXTEND = [0.3, 0.2]                                     # a pick at 0.4 extends to 0.3, then 0.2
TABLE = "table"                                         # today's value in the rule's terms (not on the d grid)
TAUS = (0.10, 0.25, 0.50, 0.75, 0.90)
TARGETS = tuple(range(2021, 2027))
SOUND = "season weights read from each fit's own loss instead of chosen"
THIN_SEASONS, THIN_ROWS = 4, 300
TOP_N = {"QB": 12, "K": 12, "DEF": 12, "RB": 24, "WR": 24, "TE": 24}
KEEP_CLOSE = 42.0     # close pairs for keepers: 3 points a game (pairwise.CLOSE) over the 14 target weeks
OUT = ROOT / ".cache" / "calib_season" / "sideb"
REG = ROOT / "reports" / "registry" / "calib_season_20261227.jsonl"
IDEA = "side_fit_season_share"


# ---------------------------------------------------------------------------
# Schemes (standard library)
def decay_table(d: float, n: int = len(TODAY)) -> list:
    """w = d^b for b seasons back, b = 0..n-1 (0 beyond, as today's table); unnormalised: every fit renormalises."""
    return [float(d) ** b for b in range(n)]


def ramp_share_fn(state: dict):
    """The data policy's ramp as a season-share function for sim.fit: past seasons 0.7 each, the current
    season by the weeks it has in the fit (state["week"] - 1)."""
    import model as MD
    return lambda s, cur: MD.ramp_share(s, cur, max(state["week"] - 1, 0))


def normalised(t) -> list:
    s = sum(t)
    return [round(x / s, 4) for x in t]


def scheme_name(d) -> str:
    return "today" if d == TABLE else f"d{float(d):.1f}"


def scheme_table(name: str) -> list:
    if name == "today":
        return list(TODAY)
    if name.startswith("d"):
        return decay_table(float(name[1:]))
    raise ValueError(name)


class table:
    """with table(module, "SEASON_SHARE", values): the module's own table is replaced and restored."""

    def __init__(self, mod, name, values):
        self.mod, self.name, self.new = mod, name, values

    def __enter__(self):
        self.old = getattr(self.mod, self.name)
        setattr(self.mod, self.name, type(self.old)(self.new))
        return self

    def __exit__(self, *a):
        setattr(self.mod, self.name, self.old)


def ramp_past(back: int, n: int = 6, decay: float = 0.7) -> float:
    """The data policy's ramp for a fit with no current-season rows: 0.7^(back-1) / Z. Proportional to
    decay_table(0.7) on back >= 1, so such a fit's ramp IS d = 0.7 (asserted in the tests)."""
    return decay ** (back - 1) / sum(decay ** k for k in range(n)) if 1 <= back <= n else 0.0


# ---------------------------------------------------------------------------
# Paired statistics (standard library)
def paired(diff, clusters) -> dict:
    """Mean of diff (+ = the change better) with its SE clustered: {gain, se, n}."""
    n = len(diff)
    if not n:
        return {"gain": 0.0, "se": None, "n": 0}
    m = sum(diff) / n
    cs, cn = defaultdict(float), defaultdict(int)
    for x, c in zip(diff, clusters):
        cs[c] += x
        cn[c] += 1
    G = len(cs)
    if G < 2:
        return {"gain": m, "se": None, "n": n}
    v = G / (G - 1) * sum((cs[c] - cn[c] * m) ** 2 for c in cs)
    return {"gain": m, "se": math.sqrt(v) / n, "n": n}


def per_season(la, lb, seasons, clusters, mask=None) -> dict:
    """{season: {gain, se, mae_a, mae_b, n, z}}: A = today's, B = the change, on identical rows."""
    by = defaultdict(list)
    for i, s in enumerate(seasons):
        if mask is None or mask[i]:
            by[s].append(i)
    out = {}
    for s, ix in sorted(by.items()):
        p = paired([la[i] - lb[i] for i in ix], [clusters[i] for i in ix])
        p["mae_a"] = sum(la[i] for i in ix) / len(ix)
        p["mae_b"] = sum(lb[i] for i in ix) / len(ix)
        p["z"] = (0.0 if p["gain"] == 0 else None) if not p["se"] else p["gain"] / p["se"]
        if p["se"] is None and p["gain"] == 0:
            p["se"] = 0.0
        out[s] = p
    return out


def pool_equal(per: dict, seasons=None) -> dict:
    """Seasons at equal weight: gain = mean of season gains, se = sqrt(sum se^2) / k."""
    ss = [s for s in (seasons or per) if s in per and per[s]["n"]]
    if not ss:
        return {"gain": 0.0, "se": None, "z": None, "n": 0}
    k = len(ss)
    g = sum(per[s]["gain"] for s in ss) / k
    se = math.sqrt(sum((per[s]["se"] or 0.0) ** 2 for s in ss)) / k
    a = sum(per[s]["mae_a"] for s in ss) / k
    return {"gain": g, "se": se, "z": (g / se if se else (0.0 if g == 0 else None)), "n": sum(per[s]["n"] for s in ss),
            "mae_a": a, "mae_b": sum(per[s]["mae_b"] for s in ss) / k, "pct": g / a if a else None, "seasons": k}


# ---------------------------------------------------------------------------
# The registered scoring of one cell (standard library)
def score_cell(name, meta, loss, grid, targets=None, extra=None) -> dict:
    """meta: {"season": [...], "cluster": [...], "subset": [0/1...]}; loss: {scheme: [per-row loss]} with "today"
    and every d of `grid`. Returns the cell's report (curve, nested path, derived d, verdict, pass rule)."""
    import protocol as P
    seasons, cl, sub = meta["season"], meta["cluster"], meta["subset"]
    targets = sorted(set(seasons)) if targets is None else list(targets)
    la = loss["today"]
    ctrl = per_season(la, la, seasons, cl)
    assert all(v["gain"] == 0 for v in ctrl.values()), "the control must score exactly 0"
    grid = sorted(grid)
    by = defaultdict(list)
    for i, s in enumerate(seasons):
        by[s].append(i)
    lbs = {s: {d: sum(loss[scheme_name(d)][i] for i in ix) / len(ix) for d in grid} for s, ix in by.items()}
    today_by = {s: sum(la[i] for i in ix) / len(ix) for s, ix in by.items()}

    def se_for(S):
        def se(b, v):
            lb, lv = loss[scheme_name(b)], loss[scheme_name(v)]
            per = per_season(lb, lv, seasons, cl, mask=[s in S for s in seasons])
            return pool_equal(per, S)["se"]
        return se

    fixed = {}
    for d in grid:
        per = per_season(la, loss[scheme_name(d)], seasons, cl)
        fixed[d] = {"pooled": pool_equal(per, targets), "seasons": per}
    nest = R.nested(targets, grid, lbs, se_for, TABLE)
    path = [loss[scheme_name(nest[s]["value"])][i] for i, s in enumerate(seasons)]
    nper = per_season(la, path, seasons, cl)
    nsub = per_season(la, path, seasons, cl, mask=sub)
    npool, spool = pool_equal(nper, targets), pool_equal(nsub, targets)
    rd = lambda x: None if x is None else round(x, 5)   # noqa: E731
    v = P.verdict({s: {k: d[k] for k in ("gain", "se", "mae_a", "mae_b", "n")} for s, d in nper.items()},
                  subset={"gain": spool["gain"], "se": spool["se"], "z": spool["z"], "n": spool["n"]},
                  sound=SOUND, seasons=tuple(targets))
    der = R.pick(grid, R.pooled_curve(lbs, targets), se_for(targets), TABLE)
    dv = der["pick"]
    dfix = fixed[dv] if dv != TABLE else None
    scoreable = [s for s in targets if s in by and any(lbs[s][d] != today_by[s] for d in grid)]
    n = len(seasons)
    thin = len(scoreable) < THIN_SEASONS or n < THIN_ROWS
    blocks = [b["season"] for b in (v.get("season_block") or [])]
    ok, why = R.passes(adopt=bool(v["adopt"]), derived=dv, today=TABLE, edge=der["edge"], inert=der["inert"],
                       fixed_gain=dfix["pooled"]["gain"] if dfix else None, pick_right_z=None, guards=len(blocks))
    if thin:
        ok = False
        why.append(f"thin: {len(scoreable)} scoreable target seasons, {n} rows (never adopted from this run)")
    pz = lambda d: {k: rd(d.get(k)) for k in ("gain", "se", "z", "pct", "mae_a", "mae_b", "n")}   # noqa: E731
    return {
        "cell": name, "n": n, "targets": targets, "scoreable": scoreable, "thin": thin, "grid": grid,
        "n_by_season": {s: len(by[s]) for s in targets if s in by},
        "today": {"pooled": rd(sum(today_by[s] for s in targets if s in by) / len([s for s in targets if s in by])),
                  "seasons": {s: rd(today_by[s]) for s in targets if s in by}},
        "curve": {scheme_name(d): {"loss": rd(R.pooled_curve(lbs, targets)[d]), **pz(fixed[d]["pooled"]),
                                   "season_z": {s: rd(x["z"]) for s, x in fixed[d]["seasons"].items()}} for d in grid},
        "nested": {"picks": {s: nest[s]["value"] for s in targets}, "kinds": {s: nest[s]["kind"] for s in targets},
                   "pooled": pz(npool), "seasons": {s: pz(d) for s, d in nper.items()},
                   "subset": pz(spool), "subset_seasons": {s: pz(d) for s, d in nsub.items()}},
        "verdict": {"adopt": bool(v["adopt"]), "verdict": v.get("verdict"), "path": v.get("path"),
                    "reasons": v.get("reasons"), "season_block": v.get("season_block"), "guard": v.get("guard")},
        "derived": {"d": dv, "kind": der["kind"], "best": der["best"], "plateau": der["plateau"], "flat": der["flat"],
                    "inert": der["inert"], "edge": der["edge"],
                    "table": None if dv == TABLE else normalised(decay_table(dv)),
                    "fixed": pz(dfix["pooled"]) if dfix else None,
                    "fixed_season_z": {s: rd(x["z"]) for s, x in dfix["seasons"].items()} if dfix else None},
        "passes": ok, "why_stands": why, **(extra or {}),
    }


def needs_extension(cell: dict):
    """The next lower d to run when the derived or a nested pick sits on the grid's low edge (at most twice)."""
    g = cell["grid"]
    picks = [cell["derived"]["d"]] + list(cell["nested"]["picks"].values())
    if g[0] in picks:
        nxt = [d for d in EXTEND if d < g[0]]
        return nxt[0] if nxt else None
    return None


# ---------------------------------------------------------------------------
# (1) sim.fit
def sim_rows():
    import sim_fit as SF
    raw = SF.load_rows()
    doc = SF.pregame_projections(raw, SF.CACHE)
    return SF.attach(raw, doc["proj"], SF.reserve_status())


def sim_scored(rows):
    """The scored rows (as sim_fit.coverage: chance above 0, fantasy-relevant projection) with the top-N flag."""
    import sim
    rank = defaultdict(list)
    for i, r in enumerate(rows):
        if r["p_play"] > 0:
            rank[(r["season"], r["week"], r["pos"])].append((-r["proj"], i))
    top = set()
    for k, xs in rank.items():
        top.update(i for _, i in sorted(xs)[:TOP_N[k[2]]])
    idx = [i for i, r in enumerate(rows) if r["season"] in TARGETS and r["p_play"] > 0 and sim.relevant(r["pos"], r["proj"])]
    return idx, top


def pinball(y, q, taus=TAUS) -> float:
    return sum((t * (y - x) if y >= x else (t - 1) * (y - x)) for t, x in zip(taus, q)) / len(taus)


def run_sim(schemes):
    import sim
    import model as M
    assert list(sim.SEASON_SHARE) == TODAY
    OUT.mkdir(parents=True, exist_ok=True)
    rows = sim_rows()
    idx, top = sim_scored(rows)
    served = sim.load_params().get("spread") or {}
    weeks = defaultdict(list)
    for i in idx:
        weeks[(rows[i]["season"], rows[i]["week"])].append(i)
    meta = {"season": [rows[i]["season"] for i in idx], "week": [rows[i]["week"] for i in idx],
            "pos": [rows[i]["pos"] for i in idx], "subset": [int(i in top) for i in idx],
            "cluster": [f"{rows[i]['season']}-{rows[i]['week']}-{rows[i]['team']}" for i in idx],
            "current_rows": True, "served_spread": served}
    (OUT / "sim_meta.json").write_text(json.dumps(meta))
    pos_of = {i: k for k, i in enumerate(idx)}
    orig_share, orig_fit_share, orig_marg = sim.season_share, sim.fit_share, sim._marginal
    for sc in schemes:
        t0 = time.time()
        res = {k: [0.0] * len(idx) for k in ("pin", "cover", "pin_sp", "cover_sp")}
        state = {"week": 1}
        if sc == "ramp":      # the current season by the weeks it has in the fit (week - 1), past seasons 0.7 each
            # sim.fit reads sim.fit_share since the derived_calib wiring (season_share before it): patch both,
            # or the ramp silently scores today's table.
            sim.season_share = sim.fit_share = ramp_share_fn(state)
            ctx = table(sim, "SEASON_SHARE", TODAY)
        else:
            ctx = table(sim, "SEASON_SHARE", scheme_table(sc))
        try:
            with ctx:
                for (s, w), ix in sorted(weeks.items()):
                    state["week"] = w
                    params = sim.fit(rows, s, w)
                    for tag, pp in (("", params), ("_sp", {**params, "spread": served})):
                        memo = {}
                        sim._marginal = lambda pos, p, memo=memo: memo.setdefault(pos, orig_marg(pos, p))
                        for i in ix:
                            r = rows[i]
                            q = sim.player_quantiles(r["pos"], r["proj"], r["p_play"], pp, TAUS)
                            if q is None:
                                raise SystemExit(f"no distribution for {r['pos']} {s} W{w}")
                            q = q["q"]
                            res["pin" + tag][pos_of[i]] = pinball(r["actual"], q)
                            res["cover" + tag][pos_of[i]] = int(q[0] - 1e-9 <= r["actual"] <= q[4] + 1e-9)
                        sim._marginal = orig_marg
        finally:
            sim.season_share, sim.fit_share, sim._marginal = orig_share, orig_fit_share, orig_marg
        (OUT / f"sim_{sc}.json").write_text(json.dumps(res))
        print(sc, len(idx), round(sum(res["pin"]) / len(idx), 5), round(sum(res["cover"]) / len(idx), 4),
              f"{time.time() - t0:.0f}s", flush=True)
    assert list(sim.SEASON_SHARE) == TODAY


# ---------------------------------------------------------------------------
# (2) keepers: fit_carryover and fit_prospect
def keeper_data():
    import csv
    import keepers as K
    import keepers_fit as KF
    import season_state as SS
    import sim_fit as SF
    from own_model import load_draft
    import own_model_eval as E
    scoring, players = SF.sim_scoring(), SF.sleeper_players()
    try:
        cur, now_week = KF.set_window()
    except Exception as e:   # offline: the window as committed
        cur, now_week = KF.CUR["season"], KF.CUR["week"]
        print("set_window failed, using", cur, now_week, repr(e)[:80])
    last = {s: SS.regular_last_week(s) for s in KF.SEASONS}
    last[cur] = now_week
    # Offline: Sleeper's week-1 stat lines of 2020-25 are not in the cache and the API is unreachable here, so
    # every season is read from week 2 (the target is Weeks 2-14, the base season's games from week 2): the
    # registered diagnostic keepers_offline_rows, not the registered rows.
    orig_ws = KF.week_stats
    KF.week_stats = lambda s, w: {} if w == 1 else orig_ws(s, w)
    full = {s: KF.season_table(s, last[s], scoring, players) for s in KF.SEASONS}
    crows = KF.pairs(full, players)
    ids = {}
    with (KF.CACHE / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("sleeper_id") not in (None, "", "NA"):
                ids[r["sleeper_id"]] = r.get("gsis_id")
    dg = load_draft(KF.CACHE / "db_playerids.csv")
    draft = {sid: dg[g] for sid, g in ids.items() if g in dg}
    tables = KF.young_tables(KF.SEASONS, scoring, players, last)
    hist = E.history_from_cache()
    prows = KF.prospect_rows(tables, players, draft, KF.team_ppg(KF.CACHE / "games.csv"),
                             lambda pid, s: K.opportunity_share(hist, ids.get(pid), s),
                             KF.prospect_extra_inputs(hist, ids))
    KF.week_stats = orig_ws
    # The league's drafts are not in the offline cache either, so the keeper round is not known. Proxy (same
    # diagnostic): a QB, RB, WR or TE outside the base season's top 84 by points (7 rounds x 12 teams).
    rounds = {}
    for s, tb in full.items():
        sk = sorted(((x["pts14"], pid) for pid, x in tb.items() if x["pos"] in ("QB", "RB", "WR", "TE")), reverse=True)
        early = {pid for _, pid in sk[:84]}
        rounds[s] = {pid: 1 for pid in early}
        rounds[s].update({pid: 1 for pid, x in tb.items() if x["pos"] in K.NO_KEEP})
    return crows, prows, rounds, {"cur": cur, "week": now_week, "weeks": "2-14 every season (offline)",
                                  "subset": "proxy: outside the base season's top 84 QB/RB/WR/TE by points"}


def late_keeper(rounds, season, pid):
    """1 when his keeper round is 7 or later (undrafted: round 7; drafted in round r: r - 1), 0 when earlier,
    None when the league has no draft for the base season."""
    if season not in rounds:
        return None
    r = rounds[season].get(pid)
    return int(r is None or r - 1 >= 7)


def run_keepers(schemes):
    import keepers as K
    import keepers_fit as KF
    assert list(K.SEASON_SHARE) == TODAY
    OUT.mkdir(parents=True, exist_ok=True)
    crows, prows, rounds, win = keeper_data()
    out = {"meta": None, "loss": {}, "pred": {}, "window": win}
    for sc in schemes:
        with table(K, "SEASON_SHARE", scheme_table(sc)):
            meta = {k: [] for k in ("season", "cluster", "subset", "late_known", "part", "pos", "y")}
            loss, pred = [], []
            for t in TARGETS:
                cm, pm = KF.fit_carryover(crows, t), KF.fit_prospect(prows, t)
                for part, rs, m in (("carryover", crows, cm), ("prospect", prows, pm)):
                    for r in rs:
                        if r["target"] != t or r["pos"] not in m:
                            continue
                        if part == "carryover":
                            p = K.project(r["pos"], r["ppg"], r["games"], r["age"], {"carryover": cm})[0]
                        else:
                            p = K.prospect_project(r["pos"], r, {"prospect": pm})[0]
                        lk = late_keeper(rounds, r["season"], r["pid"])
                        meta["season"].append(t); meta["cluster"].append(r["pid"]); meta["part"].append(part)
                        meta["subset"].append(int(bool(lk))); meta["late_known"].append(int(lk is not None))
                        meta["pos"].append(r["pos"]); meta["y"].append(r["y"])
                        loss.append(abs(p - r["y"])); pred.append(p)
        if out["meta"] is None:
            out["meta"] = meta
        assert meta["cluster"] == out["meta"]["cluster"], "schemes must score identical rows"
        out["loss"][sc], out["pred"][sc] = loss, pred
        print(sc, len(loss), round(sum(loss) / max(len(loss), 1), 4), flush=True)
    assert list(K.SEASON_SHARE) == TODAY
    (OUT / "keepers.json").write_text(json.dumps(out))


# ---------------------------------------------------------------------------
# (3) def_absences: the registered loss (DEF MAE) does not read DATA_POLICY; what is scored here is the
# registered diagnostic defabs_outcome_loss: the effects' own target, a defense's outcomes with the fitted
# multipliers against the same expectation without them.
def defabs_readers() -> dict:
    """Static probe: which scripts read def_absences' fitted effects (fit_effects, fit_effects_fe, load_effects,
    multipliers). The DEF evaluator behind research_def_gone.md (def_components_eval.py) must not be one."""
    hits = {}
    for p in sorted((ROOT / "scripts").glob("*.py")):
        if p.name == "def_absences.py":
            continue
        t = p.read_text()
        found = [k for k in ("fit_effects_fe", "fit_effects(", "load_effects", ".multipliers(", "DA.DATA_POLICY", "DA._policy")
                 if k in t]
        if found:
            hits[p.name] = found
    return hits


def run_defabs(schemes):
    import def_absences as DA
    import qb_context_eval as QE
    import qb_proj as QP
    from sources import FIRST_SEASON
    assert list(DA.DATA_POLICY) == TODAY
    OUT.mkdir(parents=True, exist_ok=True)
    cur = 2026
    f = QE.readonly_fetcher()
    schedule = f.schedule_all()
    data = {s: DA.load_season(f, s, cur) for s in range(FIRST_SEASON, cur + 1)}
    absn = DA.Absences(data, schedule)
    pbp = {s: QP.pbp_games(f, s, cur) for s in range(FIRST_SEASON, cur + 1)}
    outc = DA.team_outcomes(pbp, absn, schedule)
    idx = {"def": defaultdict(list), "off": defaultdict(list)}
    for k in sorted(outc):
        idx["def"][k[2]].append((k[0], k[1], k))
        idx["off"][outc[k]["opp"]].append((k[0], k[1], k))
    lg = {}
    for s in TARGETS:    # the league rate known before the season starts (last season's)
        rows = [o for (ys, _, _), o in outc.items() if ys == s - 1]
        lg[s] = {n: (sum(o[a] for o in rows) / max(sum(o[b] for o in rows), 1.0)) for n, (a, b) in DA.RATE.items()}
    keys = []
    for (s, w, team), o in sorted(outc.items()):
        if s in TARGETS and w >= 2:
            st = absn.state(team, s, w)
            if st and st["games"] >= 3:
                keys.append(((s, w, team), st))
    base = {}            # the expectation without absences, per row and outcome
    for k, st in keys:
        s, w, team = k
        o = outc[k]
        e = {}
        for name, (a, b) in DA.RATE.items():
            L = lg[s][name]
            if o[b] and L:
                e[name] = (o[a], o[b] * DA._window_rate(outc, idx, team, s, w, "def", a, b, L)
                           * DA._window_rate(outc, idx, o["opp"], s, w, "off", a, b, L) / L)
        if o["imp"] is not None:
            e["pts"] = (o["pts"], o["imp"])
        base[k] = e
    names = list(DA.RATE) + ["pts"]
    out = {"meta": {"season": [k[0] for k, _ in keys],
                    "cluster": [f"{k[0]}-{k[1]}-{'-'.join(sorted((k[2], outc[k]['opp'])))}" for k, _ in keys],
                    "subset": [int(st["d_rush"] >= DA.KEY_RUSH or st["d_cov"] >= DA.KEY_COV) for _, st in keys],
                    "moved": [int(st["d_rush"] > 0 or st["d_cov"] > 0) for _, st in keys]},
           "loss": {}, "none": {}, "readers": defabs_readers(), "effects": {}}
    for fit_name, fit in (("fe", DA.fit_effects_fe), ("window", DA.fit_effects)):
        for sc in schemes:
            with table(DA, "DATA_POLICY", scheme_table(sc)):
                eff = {s: fit(absn, outc, s) for s in TARGETS}
            res = {n: [] for n in names}
            for k, st in keys:
                m = DA.multipliers(st, eff[k[0]])
                for n in names:
                    x = base[k].get(n)
                    res[n].append(None if x is None else abs(x[0] - x[1] * m[n]))
            out["loss"][f"{fit_name}|{sc}"] = res
            out["effects"][f"{fit_name}|{sc}"] = {s: {n: [e.get("rush"), e.get("cov")] for n, e in eff[s]["effects"].items()}
                                                  for s in TARGETS}
            print(fit_name, sc, {n: round(sum(v for v in res[n] if v is not None) / max(sum(v is not None for v in res[n]), 1), 4)
                                 for n in names}, flush=True)
    out["none"] = {n: [None if base[k].get(n) is None else abs(base[k][n][0] - base[k][n][1]) for k, _ in keys] for n in names}
    assert list(DA.DATA_POLICY) == TODAY
    (OUT / "defabs.json").write_text(json.dumps(out))


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sim", "keepers", "defabs", "score"])
    ap.add_argument("--schemes", default=",".join(["today"] + [scheme_name(d) for d in GRID]))
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args()
    sch = [s for s in a.schemes.split(",") if s]
    if a.cmd == "sim":
        run_sim(sch)
    elif a.cmd == "keepers":
        run_keepers(sch)
    elif a.cmd == "defabs":
        run_defabs(sch)
    else:
        import report_b
        report_b.main(record=a.record)


if __name__ == "__main__":
    main()
