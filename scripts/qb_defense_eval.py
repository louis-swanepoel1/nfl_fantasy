"""Offline evaluation: QB vs defense (numpy; not a runtime module).

    python scripts/qb_defense_eval.py      # writes reports/qb_defense.json, prints a summary

1. Defensive absences (def_absences.py): effects of missing pass rushers and
   defensive backs on a defense's sack, pressure, yards/att, TD, INT, scramble
   rates and points allowed, fitted for each target season on earlier seasons only.
2. Variants of our component QB projection (qb_proj.py), each against the current
   settings on identical rows, walk-forward (every week's projection uses only
   earlier games; the calibration only earlier seasons):
     absences      opponent rates scaled for who is out (ABS_EXP)
     sack model    a separate exponent on the opponent's sack factor; the opponent's
                   pressure rate in place of its sack rate; a QB-tendency x pressure
                   interaction (SACK_INTER)
     script rush   rushing calibrated on spread and total (QB runs vs game script)
     script pass   attempts / yards / TDs / sacks calibrated on spread and total, and a
                   big-favourite term in the volume regression (FAV_TERM)
3. Matrix factors, ridge as matrix.fit (data-policy ramp): Sleeper recalibrated vs
   Sleeper + the opposing defense's rush_out / cov_out, against raw Sleeper (the
   QB champion); WR and TE: their chosen design + the same factors.

Selection on 2025 (Weeks 2-18); confirmation on 2026 Weeks 2-10, untouched. Bar:
more than 2 SE (paired, clustered by team-game) and at least 0.5% of error.
"""
from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import def_absences as DA  # noqa: E402
import qb_context_eval as QE  # noqa: E402
import qb_proj as QP  # noqa: E402
import qb_proj_eval as QPE  # noqa: E402
from sources import FIRST_SEASON, ROOT  # noqa: E402

CURRENT = 2026
OUT = ROOT / "reports" / "qb_defense.json"
SEL, CONF = (2025, range(2, 19)), (2026, range(2, 11))
DEFAULTS = {"ABS_EXP": 0.0, "SACK_EXP": None, "SACK_SOURCE": "sack", "SACK_INTER": 0.0, "FAV_TERM": False,
            "CAL_SCRIPT": (), "CAL_SCRIPT_MULT": False}
PASS_STATS = ("pass_att", "pass_yd", "pass_td", "pass_sack", "pass_int")
RUSH_STATS = ("rush_yd", "rush_td")
VARIANTS = {
    "absences x0.5": {"ABS_EXP": 0.5},
    "absences x1": {"ABS_EXP": 1.0},
    "sack exponent 0.75": {"SACK_EXP": 0.75},
    "sack exponent 1.0": {"SACK_EXP": 1.0},
    "sack from opp pressure ^0.5": {"SACK_SOURCE": "pressure", "SACK_EXP": 0.5},
    "sack from opp pressure ^1.0": {"SACK_SOURCE": "pressure", "SACK_EXP": 1.0},
    "sack interaction +0.5": {"SACK_INTER": 0.5},
    "sack interaction +1.0": {"SACK_INTER": 1.0},
    "script rushing (spread, total)": {"CAL_SCRIPT": RUSH_STATS},
    "script passing (spread, total)": {"CAL_SCRIPT": PASS_STATS},
    "big-favourite volume term": {"FAV_TERM": True},
    "script passing + favourite term": {"CAL_SCRIPT": PASS_STATS, "FAV_TERM": True},
    "script rushing + passing": {"CAL_SCRIPT": RUSH_STATS + PASS_STATS},
    "script passing (multiplicative)": {"CAL_SCRIPT": PASS_STATS, "CAL_SCRIPT_MULT": True},
    "script rushing (multiplicative)": {"CAL_SCRIPT": RUSH_STATS, "CAL_SCRIPT_MULT": True},
    "absences x1 + opp pressure sacks": {"ABS_EXP": 1.0, "SACK_SOURCE": "pressure", "SACK_EXP": 1.0},
}
COMPONENT = {"pass_sack": "sacks", "rush_yd": "rushing yards", "pass_att": "attempts", "pass_yd": "passing yards",
             "pass_td": "passing TDs", "pass_int": "INTs"}


def setv(cfg: dict, pj) -> None:
    for k, v in {**DEFAULTS, **cfg}.items():
        setattr(QP, k, v)
    pj._cal.clear(); pj._vol.clear(); pj._prior.clear()


def project_rows(pj, rows):
    out = []
    for r in rows:
        p = pj.project(r["gsis"], r["team"], r["season"], r["week"])
        out.append(p)
    return out


def errors(rows, proj):
    return [(p["pts"] if p else (r.get("recent") or 0.0)) - r["actual"] for r, p in zip(rows, proj)]


def component_errors(pj, rows, proj):
    """Per stat: (projected - actual) on the expected starters' rows."""
    out = defaultdict(list)
    for r, p in zip(rows, proj):
        if not p or not r["_starter"]:
            out["_cl"].append(None)
            continue
        act = pj.actual_line(r["gsis"], r["season"], r["week"], r["team"])
        if not act:
            out["_cl"].append(None)
            continue
        out["_cl"].append(r["_cl"])
        for k in COMPONENT:
            out[k].append((p["stats"][k] - act[k], r["_cl"]))
    return out


def summary(base, var, rows):
    cl = [r["_cl"] for r in rows]
    g = QE.gain(base, var, cl)
    ii = [i for i, r in enumerate(rows) if r["_starter"]]
    gs = QE.gain([base[i] for i in ii], [var[i] for i in ii], [cl[i] for i in ii])
    g["starters"] = {k: gs[k] for k in ("n", "gain", "se", "z", "pct")}
    g["mae"] = round(float(np.mean(np.abs(var))), 4)
    return g


# ---------------------------------------------------------------------------
# Ridge as matrix.fit (data-policy ramp), numpy
# ---------------------------------------------------------------------------
def ramp_fit(rows, positions, current, names):
    import matrix as M
    from model import ramp_share
    data = [(r, M._vector(r, names)) for r in rows
            if r["pos"] in positions and r.get("played") and r.get("actual") is not None]
    if len(data) < 30:
        return None
    cur_weeks = len({r["week"] for r, _ in data if r["season"] == current})
    count = defaultdict(int)
    for r, _ in data:
        count[r["season"]] += 1
    w = np.array([ramp_share(r["season"], current, cur_weeks) / count[r["season"]] for r, _ in data])
    X = np.array([x for _, x in data]); y = np.array([r["actual"] for r, _ in data])
    tw = w.sum()
    mu = (w[:, None] * X).sum(0) / tw
    sd = np.sqrt((w[:, None] * (X - mu) ** 2).sum(0) / tw); sd[sd == 0] = 1.0
    Z = np.column_stack([np.ones(len(X)), (X - mu) / sd])
    lam = M.RIDGE * tw / len(data)
    A = Z.T @ (w[:, None] * Z) + lam * np.diag([0.0] + [1.0] * len(names))
    return names, mu, sd, np.linalg.solve(A, Z.T @ (w * y))


def matrix_test(rows_by_season, season, weeks, absn, pos, base_names, extra, raw_ref=None):
    """Walk-forward: base design vs base + extra factors (and vs raw Sleeper if raw_ref)."""
    import matrix as M
    group = (pos,) if pos in ("QB", "TE") else tuple(p for p, g in M.GROUPS.items() if g == "skill")
    past = [r for s in range(FIRST_SEASON, season) for r in rows_by_season[s]]
    ea, eb, er, cl = [], [], [], []
    for w in weeks:
        cur = rows_by_season[season]
        train = past + [r for r in cur if r["week"] < w]
        test = [r for r in cur if r["week"] == w and r["pos"] == pos and r.get("played") and r.get("actual") is not None
                and max(r.get("sleeper") or 0, r.get("recent") or 0, r.get("vol") or 0) >= 3]
        if not test:
            continue
        fa = ramp_fit(train, group, season, list(base_names))
        fb = ramp_fit(train, group, season, list(base_names) + list(extra))
        for r in test:
            ea.append(QE.np_predict(fa, r) - r["actual"])
            eb.append(QE.np_predict(fb, r) - r["actual"])
            sl = r["sleeper"] if r.get("sleeper") is not None else (r.get("recent") or 0.0)
            er.append(sl - r["actual"])
            cl.append(QE.cluster(r))
    out = {"vs_base": QE.gain(ea, eb, cl), "base_mae": round(float(np.mean(np.abs(ea))), 4),
           "with_mae": round(float(np.mean(np.abs(eb))), 4)}
    if raw_ref:
        out["vs_raw_sleeper"] = QE.gain(er, eb, cl)
        out["base_vs_raw_sleeper"] = QE.gain(er, ea, cl)
    return out


def attach_factors(rows, absn):
    cache = {}
    for r in rows:
        key = (r["season"], r["week"], r["team"])
        if key not in cache:
            opp = absn.schedule.get(key)
            st = absn.state(opp, *key[:2]) if opp else None
            cache[key] = (st["d_rush"], st["d_cov"]) if st else (0.0, 0.0)
        r["opp_rush_out"], r["opp_cov_out"] = cache[key]


# ---------------------------------------------------------------------------
def main():
    t0 = time.time()
    f = QE.readonly_fetcher()
    cfg = json.loads((ROOT / "config.json").read_text())
    league = f.sleeper_cached(f"/league/{cfg['league_id']}", 7 * 86400)
    ctx, pj = QPE.build(f, league)
    schedule = f.schedule_all()
    data = {s: DA.load_season(f, s, CURRENT) for s in range(FIRST_SEASON, CURRENT + 1)}
    absn = DA.Absences(data, schedule)
    pbp = {s: QP.pbp_games(f, s, CURRENT) for s in range(FIRST_SEASON, CURRENT + 1)}
    outc = DA.team_outcomes(pbp, absn, schedule)
    print(f"loaded in {time.time() - t0:.0f}s: {len(outc)} defense games", flush=True)

    # 1. Effects, one fit per target season (earlier seasons only)
    effects = {s: DA.fit_effects_fe(absn, outc, s) for s in range(FIRST_SEASON + 1, CURRENT + 1)}
    effects_window = {s: DA.fit_effects(absn, outc, s) for s in (2025, 2026)}
    off = {s: {k: (round(v, 3) if isinstance(v, float) else v) for k, v in absn.off_report_table(s).items()}
           for s in (2025, 2026)}
    for s in (2025, 2026):
        print(s, {k: (v["rush_raw"], v["rush_se"], v["cov_raw"], v["cov_se"]) for k, v in effects[s]["effects"].items()})
    print("off-report table", off)
    # How often key players are out, and the size of the shares
    dist = defaultdict(list)
    for (s, w, team) in outc:
        if s in (2024, 2025) and w >= 2:
            st = absn.state(team, s, w)
            if st:
                dist["d_rush"].append(st["d_rush"]); dist["d_cov"].append(st["d_cov"])
    shares = {k: {"mean": round(float(np.mean(v)), 4), "p90": round(float(np.percentile(v, 90)), 4),
                  "share_over_0.15": round(float(np.mean(np.array(v) > 0.15)), 3)} for k, v in dist.items()}
    print("shares", shares)

    pj.def_adjust = lambda opp, s, w: DA.multipliers(absn.state(opp, s, w), effects.get(s))
    pj.def_prs = {k: o["prs"] for k, o in outc.items()}

    rows = {s: QPE.graded(QPE.qb_rows(s, range(2, 19))) for s in range(FIRST_SEASON + 2, CURRENT)}
    rows[CURRENT] = QPE.graded(QPE.qb_rows(CURRENT, range(2, 11)))
    for rs in rows.values():
        QPE.attach(pj, ctx, rs)
    sets = {"selection_2025": rows[SEL[0]], "confirm_2026": rows[CONF[0]]}

    # 2. qb_proj variants
    setv({}, pj)
    base = {k: project_rows(pj, v) for k, v in sets.items()}
    base_err = {k: errors(sets[k], base[k]) for k in sets}
    base_comp = {k: component_errors(pj, sets[k], base[k]) for k in sets}
    sl_err = {k: [(r["sleeper"] if r.get("sleeper") is not None else (r.get("recent") or 0.0)) - r["actual"]
                  for r in v] for k, v in sets.items()}
    report = {"bar": {"z": QE.BAR_Z, "pct": QE.BAR_PCT}, "rows": {k: len(v) for k, v in sets.items()},
              "baseline_mae": {k: round(float(np.mean(np.abs(v))), 4) for k, v in base_err.items()},
              "sleeper_mae": {k: round(float(np.mean(np.abs(v))), 4) for k, v in sl_err.items()},
              "effects": {str(s): e for s, e in effects.items()},
              "effects_window": {str(s): e for s, e in effects_window.items()},
              "off_report": off, "absence_shares": shares,
              "variants": {}}
    print(f"baseline {report['baseline_mae']} sleeper {report['sleeper_mae']}", flush=True)
    proj_by_variant = {}
    for lab, cfgv in VARIANTS.items():
        setv(cfgv, pj)
        res = {}
        for k, rs in sets.items():
            pr = project_rows(pj, rs)
            if lab.startswith("absences"):
                proj_by_variant.setdefault(lab, {})[k] = pr
            e = errors(rs, pr)
            g = summary(base_err[k], e, rs)
            comp = component_errors(pj, rs, pr)
            g["components"] = {}
            for st_k, nm in COMPONENT.items():
                a = [x for x, _ in base_comp[k][st_k]]
                b = [x for x, _ in comp[st_k]]
                c = [c for _, c in comp[st_k]]
                cg = QE.gain(a, b, c)
                g["components"][nm] = {kk: cg[kk] for kk in ("gain", "se", "z", "pct")}
            g["vs_sleeper"] = QE.gain(sl_err[k], e, [r["_cl"] for r in rs])
            res[k] = g
        report["variants"][lab] = res
        s25, s26 = res["selection_2025"], res["confirm_2026"]
        print(f"{lab:34s} 2025 {s25['gain']:+.3f}±{s25['se']:.3f} ({s25['pct']:+.2f}%){' PASS' if s25['passes'] else ''}"
              f" | 2026 {s26['gain']:+.3f}±{s26['se']:.3f} ({s26['pct']:+.2f}%)"
              f" | sacks25 {s25['components']['sacks']['pct']:+.1f}% rush25 {s25['components']['rushing yards']['pct']:+.1f}%"
              f" att25 {s25['components']['attempts']['pct']:+.1f}%", flush=True)
    setv({}, pj)

    # Rows where the absence adjustment actually moved something
    for lab in ("absences x1",):
        for k, rs in sets.items():
            pr = proj_by_variant[lab][k]
            moved = [i for i, (r, p, b) in enumerate(zip(rs, pr, base[k])) if p and b and abs(p["pts"] - b["pts"]) >= 0.3]
            if moved:
                g = QE.gain([base_err[k][i] for i in moved], [errors([rs[i]], [pr[i]])[0] for i in moved],
                            [rs[i]["_cl"] for i in moved])
                report["variants"][lab][k]["rows_moved_0.3"] = {kk: g[kk] for kk in ("n", "gain", "se", "z", "pct")}

    # 3. Matrix factors
    import matrix as M
    choice, helped = M.load_selection()
    mrows = {s: [r for r in QE.load_rows(s, range(2, 19)) if r.get("team")] for s in range(FIRST_SEASON, CURRENT)}
    mrows[CURRENT] = [r for r in QE.load_rows(CURRENT, range(2, 11)) if r.get("team")]
    for rs in mrows.values():
        attach_factors(rs, absn)
    extra = list(DA.FACTORS)
    mt = {}
    for lab, (season, weeks) in (("selection_2025", SEL), ("confirm_2026", CONF)):
        mt[lab] = {"QB sleeper recal + factors": matrix_test(mrows, season, weeks, absn, "QB", ["sleeper"], extra, True)}
        for pos in ("WR", "TE"):
            sp = M.spec(choice.get(pos, "all"), pos, helped)
            names = sp[2] if sp[0] != "raw" else ["sleeper"]
            mt[lab][f"{pos} {choice.get(pos)} + factors"] = matrix_test(mrows, season, weeks, absn, pos, names, extra)
        for k, v in mt[lab].items():
            g = v["vs_base"]
            print(f"matrix {lab} {k:28s} {g['gain']:+.4f}±{g['se']:.4f} ({g['pct']:+.2f}%)"
                  + (f" | vs raw Sleeper {v['vs_raw_sleeper']['pct']:+.2f}% (base {v['base_vs_raw_sleeper']['pct']:+.2f}%)"
                     if "vs_raw_sleeper" in v else ""), flush=True)
    report["matrix"] = mt

    # 4. This week
    report["week12"] = week12(pj, absn, effects, league, f)
    OUT.write_text(json.dumps(report, indent=1, default=str))
    print(json.dumps(report["week12"], indent=1, default=str))
    print(f"done in {time.time() - t0:.0f}s")


def week12(pj, absn, effects, league, f):
    from actuals import score, week_projections
    sp_players = json.loads((f.cache_dir / "sleeper_players.json").read_text())
    proj = week_projections(f, CURRENT, 12)
    idm = f.id_map()
    out = {}
    setv({}, pj)
    week = pj.week(CURRENT, 12)
    targets = {p["name"]: (q, p) for q, p in week.items() if p["name"] in ("Caleb Williams", "Jayden Daniels")}
    for name, (q, p) in targets.items():
        opp = p["opp"]
        live = {}
        from sources import nflverse_team, norm_name
        for v in sp_players.values():
            if nflverse_team(v.get("team")) == opp and v.get("injury_status") and \
                    set(v.get("fantasy_positions") or []) & {"DL", "LB", "DB"}:
                live[norm_name(v.get("full_name") or "")] = v["injury_status"]
        st = absn.state(opp, CURRENT, 12, live)
        mult = DA.multipliers(st, effects[CURRENT])
        pj.def_adjust = lambda o, s, w, st=st: DA.multipliers(st if (o, s, w) == (opp, CURRENT, 12)
                                                              else absn.state(o, s, w), effects.get(s))
        res = {"without": {k: p[k] for k in ("pts", "dropbacks", "opp_factor")} | {"stats": p["stats"]}}
        for e in (0.5, 1.0):
            setv({"ABS_EXP": e}, pj)
            pa = pj.project(q, p["team"], CURRENT, 12)
            res[f"with_absences_x{e}"] = {k: pa[k] for k in ("pts", "dropbacks", "opp_factor")} | {"stats": pa["stats"]}
        setv({}, pj)
        spid = next((s for s, g in idm.items() if g == q), None)
        res["sleeper"] = score(proj.get(spid), league["scoring_settings"]) if proj.get(spid) else None
        res["defense"] = {k: v for k, v in st.items() if k != "out"} | {"out": st["out"][:6]}
        res["multipliers"] = mult
        out[name] = res
    return out


if __name__ == "__main__":
    main()
