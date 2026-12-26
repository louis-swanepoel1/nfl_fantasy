"""Indoor mean lift: does `mean_pts` at RB/WR/TE run low indoors? (offline; numpy). reports/research_indoor_mean.md.
Follow-up to reports/research_lead_backs.md ("Indoor is a gap in the mean only").

    PY scripts/research_indoor_mean.py register   # the gate, the one primary and every diagnostic, before any score
    PY scripts/research_indoor_mean.py measure    # task T1: the mean leftover by roof and role, the gate
    PY scripts/research_indoor_mean.py score      # task T2: the registered variants (protocol.Registry, protocol.verdict)

`register` is the project manager's pre-registration (26 Dec 2026), committed before anything was measured on the
served mean. `measure` and `score` are written by the workers against the constants below; the constants and specs
are frozen: a change to them after the registration commit is a new idea with a new name.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import protocol as P  # noqa: E402

REG = Path(__file__).resolve().parents[1] / "reports" / "registry" / "indoor_mean.jsonl"
IDEA = "indoor mean lift (RB/WR/TE mean_pts, this week)"
TARGETS = (2021, 2022, 2023, 2024, 2025, 2026)
POSITIONS = ("RB", "WR", "TE")
LEAD_COL, LEAD_MIN = "om_lead", 0.5
ROLES = ("lead", "other_rb", "wr", "te")           # lead = RB with om_lead >= 0.5; other_rb = every other RB
GROUPS = {"rb_all": ("lead", "other_rb"), "all": ROLES}
GATE_CELLS = ROLES + tuple(GROUPS)                # six gate cells, each: indoor against the same rows outdoors
INDOOR = ("dome", "closed")                        # nflverse `roof`; features.game_weather(game, live=False)["source"] == "dome"
OUTDOOR = ("outdoors", "open")                     # an open retractable roof plays outdoors
GATE_Z = 2.0
GATE_SEASONS = 4                                   # of 6: seasons whose own difference has the pooled sign
THIN_ROWS = 300                                    # reports/derivation_protocol.md: a cell under this is named thin, never open
K_GRID = (0, 150, 300, 600, 1200, 2400, 4800)      # shrink n / (n + k), n = earlier indoor target rows
K_FIXED = 600
MIN_IN, MIN_OUT = 300, 600                         # earlier indoor / outdoor target rows before any lift (else g = 0)
CLIP = 0.15                                        # |g| at most 15% of the mean
BRIER_Z = -1.0                                     # the win-odds companion: not harmful
SOUND = ("an indoor game has no wind, rain or cold and a fast surface; our RB/WR/TE mean has no roof input (own_model reads the "
         "roof only at K), so what the game line does not carry to the player is left in the leftover. The median is level "
         "indoors (reports/research_lead_backs.md: above-rate z +0.6), so the gap is in the upper tail, which only the mean "
         "carries; the mean feeds every sum (team totals, win odds, ranges, league odds).")

GATE = ("GATE (task T1; not adoptable). Frame: graded RB, WR and TE rows 2021-26 (2026 through its last graded week) on the "
        "own_model FIELDS_VERSION 21 matrices and the shipped walk-forward series, the served MEAN rebuilt as "
        "blend_model.from_members makes it: the served recipe's unshifted value v (rank recipe where it differs, else the "
        "rank-free one; no median shift) + (champion mean - champion median), floored at 0, leaned to the champion mean by "
        "blend_model.lean_weight_for; where the champion mean is missing the row is left out and counted. Sanity before any "
        "cell is read: the frame's served MEDIAN reproduces the lead-backs frame (RB MAE 4.40-4.50) and its indoor lead "
        "'mean leftover given the number' (+0.82, z +2.3) within rounding. Roof per row from the game's nflverse roof: "
        "indoor = dome or closed; outdoor = outdoors or open; blank = unknown, in neither. Six gate cells: lead (RB, om_lead "
        ">= 0.5), other_rb, wr, te, rb_all, all (RB+WR+TE). Statistic per cell: the coefficient d on the indoor flag in an "
        "OLS of points on [1, served mean, indoor flag] over the cell's rows with a known roof (role intercepts added in "
        "rb_all and all), SEs clustered by team-game, pooled; the same regression inside each season. A cell is OPEN when "
        "pooled |z| >= 2, it has 300+ indoor rows, and at least 4 of the 6 seasons carry the pooled sign. Reported beside "
        "it, never a gate: dome and closed as separate flags (and their difference with its z), the raw mean leftover "
        "(points - mean) and its z per roof class and role, the ratio sum(points)/sum(mean), squared error and MAE of the "
        "mean per cell, the above-rate of the served median, the same by season, and the count of cells expected open by "
        "chance (6 cells at |z| 2: about 0.3). TARGET SET, fixed by the gate: T = the union of the open role cells (lead, "
        "other_rb, wr, te); if no role cell is open and rb_all is, T = every RB; else if only `all` is open, T = RB+WR+TE. "
        "No cell open = stop: nothing is scored, nothing is wired.")

PRIMARY = ("PRIMARY: one indoor multiplier on the mean, k nested. For each row in the gate's target set T playing indoors "
           "(roof dome or closed), this week only: mean' = max(mean x (1 + g), 0); the median (healthy_pts, exp_pts) and "
           "every other row are untouched. g for week t = clip(n/(n+k) x [R_in / R_out - 1], -0.15, +0.15), R = sum(points) / "
           "sum(control served mean) over earlier graded T rows indoors (R_in) and outdoors (R_out); earlier = frame rows of "
           "weeks before t (2021 on); n = earlier indoor T rows; g = 0 until 300 earlier indoor and 600 earlier outdoor T "
           "rows. One g for all of T. k for target season S = the grid value (0, 150, 300, 600, 1200, 2400, 4800) with the "
           "lowest squared error of the mean on indoor T rows over the target seasons before S (ties: the larger k); 2021 "
           "uses 600. Scored paired against the control on every graded RB/WR/TE row with a known roof 2021-26: gain = "
           "(points - mean)^2 - (points - mean')^2 per row (the mean is the squared-error number; the median stays graded on "
           "MAE and does not move), per season {gain, se, z, n, pct of the control's squared error}, SEs clustered by "
           "team-game, protocol.verdict with the season check (2026 one season among six; a season blocks only below z -2; "
           "one is a guard entry, two block), subset = indoor T rows, sound = SOUND, registry_entry = this entry. COMPANION "
           "(must also hold for a pass): weekly matchup win-odds Brier through sim.py (sim_fit.brier's method) on every "
           "graded league week that can be replayed, the lifted means against the control on the same draws, paired by "
           "matchup: z >= -1. If no week can be replayed, say what is missing; the pass then needs the team-total check "
           "instead: over team-weeks with at least one indoor T player, mean(actual - sum of means) moves toward 0 and its "
           "squared error is not worse at z >= -1. Reported first (owner, 23 Dec): miss size (MAE and RMSE of the mean, mean "
           "leftover before and after, on indoor T rows and all rows) and pick-right on close pairs, which must be exactly "
           "unchanged because the ranking number does not move (count of changed picks = 0). Also reported: g and k by "
           "season, the three readings of derivation_protocol section 1 for g (nested pick, pooled optimum with a "
           "team-game bootstrap interval, plateau centre), own_views event subsets where the frame has them, and the "
           "card-range effect (p10-p90 cover on indoor T rows before and after, since sim.published_range reads the mean).")

DIAG = {
    "mean_gate": GATE,
    "k600": "the primary with k fixed at 600 (no nesting)",
    "k0": "the primary unshrunk (k = 0): the raw ratio",
    "per_role": "k600 with a separate g for each open role cell (kept separate only where two differ by 2 SE of the difference)",
    "all_skill": "k600 on every indoor RB, WR and TE row, g measured on all of them: is the lift general",
    "lead_only": "k600 on indoor lead backs only (om_lead >= 0.5), g measured on lead rows: the lead-backs report's cell",
    "dome_only": "k600 with indoor = fixed domes only (roof dome): a closed retractable roof is not certain before kickoff",
    "additive": "k600 in additive form: mean + a, a = the shrunk difference of mean leftovers (indoor minus outdoor), clipped +-1.5 points",
    "flat_all_weeks": "k600 with one g fitted on all earlier seasons only (refit once a season, not weekly): the form an exported constant would take",
    "control": "the served mean unchanged; must score exactly 0",
}


def register() -> None:
    reg = P.Registry(REG)
    reg.register(IDEA, "indoor_mean_mult", PRIMARY, primary=True)
    for name, spec in DIAG.items():
        reg.register(IDEA, name, spec if name == "mean_gate" else "Diagnostic, never adoptable: " + spec, primary=False)
    print(P.registry_table(REG))


# ---- task T1: the frame and the gate (functions only; every constant above is frozen) ----
ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "reports" / "runs" / "indoor-mean"
GATE_FILE = RUNS / "t1-gate.json"
SCRATCH = Path("/tmp/claude-0/s/411218860976/scratchpad")
MAT_DIR = SCRATCH / "wrcarry_on" / "arms" / "WRC21" / ".cache" / "blend" / "mat"     # own_model FIELDS_VERSION 21
WF_REF = "ca55a27d"                                # origin/blend-train, "Blend exports as of 2026 week 16"
WORK = SCRATCH / "indoormean"                      # the series and the champion-mean arrays (scratch only)
WF_DIR = WORK / "wf"
ROOFS = ("dome", "closed", "open", "outdoors")
RB_MAE_BAND = (4.40, 4.50)
LB_TARGET = (0.82, 2.3)                            # reports/research_lead_backs.md: indoor lead, mean leftover given the number


def _ols(X, y, cl):
    """OLS with cluster-robust SEs (research_lead_backs._ols_cl), returning the coefficients and their covariance."""
    import numpy as np
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    _, inv = np.unique(cl, return_inverse=True)
    G = inv.max() + 1
    sc = np.zeros((G, X.shape[1]))
    np.add.at(sc, inv, X * e[:, None])
    B = np.linalg.pinv(X.T @ X)
    return b, B @ (sc.T @ sc) @ B * G / max(G - 1, 1)


def _paths():
    sys.path[:0] = [str(Path(__file__).resolve().parent / "dev" / "bakeoff"), str(Path(__file__).resolve().parent / "dev" / "rainx")]


def _wf(pos):
    import subprocess
    WF_DIR.mkdir(parents=True, exist_ok=True)
    f = WF_DIR / f"{pos}.json.gz"
    if not f.exists():
        f.write_bytes(subprocess.run(["git", "-C", str(ROOT), "show", f"{WF_REF}:wf/{pos}.json.gz"], check=True,
                                     capture_output=True).stdout)
    return f


def champ_mean(pos, M=None):
    """The champion's mean (mean_pts: own_model's ridge fit, QB layer kept, no median pass), walk-forward weekly on
    the version 21 matrix: dev/bakeoff/champcheck.champ_mean with the matrix root pointed at MAT_DIR; the array is
    kept in scratch only (the shipped series carries no champion-mean series)."""
    import numpy as np
    _paths()
    import data as D
    import engines as E
    import own_model as OM
    import run as R
    f = WORK / f"champ_mean_{pos}_v21.npy"
    if f.exists():
        return np.load(f)
    M = M or D.Mat(pos, root=MAT_DIR)
    V, rows = E.legacy_values(M, sorted(set(OM.FEATURES[pos]) | {"qb_own"}))
    out = np.full(M.n, np.nan)
    mode, cp = OM.FIT_MODE[pos], OM.CALIB_POS
    OM.FIT_MODE[pos] = "mean_shift"
    OM.CALIB_POS = ()                        # the ridge fit alone: no median offset
    try:
        for s in TARGETS:
            for fw, _ in R.blocks(M, s, "weekly"):
                tr, te = M.before(s, fw), M.test(s, fw)
                m = E.champ_fs_fit(M, V, tr, s)
                if m is not None and te.any():
                    out[te] = E.champ_fs_predict(M, V, rows, m, te)
            print(pos, s, "champion mean done", flush=True)
    finally:
        OM.FIT_MODE[pos] = mode
        OM.CALIB_POS = cp
    WORK.mkdir(parents=True, exist_ok=True)
    np.save(f, out)
    return out


def _roofs():
    import csv
    out = {}
    with (ROOT / ".cache" / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            out[g["game_id"]] = (g.get("roof") or "").strip().lower()
    return out


def _frame(pos):
    """Graded rows of one position, 2021-26: y, the served median (rainx.frame: the lead-backs frame), the served mean
    rebuilt as blend_model.from_members makes it (the recipe's unshifted value + champion mean - champion median,
    floored, leaned to the champion mean by lean_weight_for), role, roof class, season, week, team-game cluster."""
    import numpy as np
    _paths()
    import blend_model as BM
    import rainx as R
    _wf(pos)
    fr = R.frame(pos, MAT_DIR, WF_DIR)
    M, key, ok = fr["M"], fr["key"], fr["ok"]
    S = R.wf_of(WF_DIR, pos)
    Sr = S["series"]
    get = lambda n: np.array([Sr[n].get(k, np.nan) for k in key], float)  # noqa: E731
    alt, r3 = get(R.ALT[pos]), get("R3")
    ch = get("champ") if "champ" in Sr else M.champ.copy()
    ch = np.where(np.isnan(ch), M.champ, ch)                 # the champion median, as rainx.frame reads it
    use = ~np.isnan(r3) & (np.abs(r3 - alt) > 1e-12)
    v = np.where(use, r3, alt)                               # the served recipe's unshifted value
    cm = champ_mean(pos, M)
    raw = np.maximum(v + (cm - ch), 0.0)
    cols = {c: R.x_of(M, c) for c in ("qb_good_delta", "q_swap", "om_newqb", "om_ret") if c in M.ci or c in M.legacy}
    imp = R.x_of(M, "implied")
    lw = np.zeros(M.n)
    for i in np.where(ok)[0]:
        row = {c: (None if np.isnan(x[i]) else float(x[i])) for c, x in cols.items()}
        lw[i] = BM.lean_weight_for(None if np.isnan(imp[i]) else float(imp[i]), pos, row)
    mean = np.maximum((1 - lw) * raw + lw * cm, 0.0)
    # the same weights must give back rainx.frame's served median (the median shift aside): a check on v, ch and lw
    has = ok & ~np.isnan(mean)
    roofs = _roofs()
    roof = np.array([roofs.get(str(g), "") for g in M.game], dtype=object)
    roof = np.where(np.isin(roof, ROOFS), roof, "")
    if pos == "RB":
        role = np.where(R.x_of(M, LEAD_COL) >= LEAD_MIN, "lead", "other_rb").astype(object)
    else:
        role = np.full(M.n, pos.lower(), dtype=object)
    tg = np.array([f"{s}-{w}-{t}" for s, w, t in zip(M.season, M.week, M.team)], dtype=object)
    return dict(pos=pos, n_ok=int(ok.sum()), n_no_champ_mean=int((ok & np.isnan(mean)).sum()),
                fields=(S.get("inputs") or {}).get("fields"), pid=M.pid[has], key=key[has],
                y=M.y[has], median=fr["served"][has], mean=mean[has], cmean=cm[has], lw=lw[has], role=role[has],
                roof=roof[has], season=M.season[has], week=M.week[has], tg=tg[has], game=M.cluster[has],
                all_y=M.y[ok], all_median=fr["served"][ok])


def _lead_backs_sanity():
    """The lead-backs frame's own statistic, recomputed with its code: indoor lead backs, the indoor coefficient in
    points on [1, served MEDIAN, indoor, wind15] against outdoor rows with known wind under 15, game clusters."""
    import numpy as np
    import research_lead_backs as LB
    fr = LB._frame()
    ok, y, p, cl = fr["ok"] & fr["lead"], fr["y"], fr["served"], fr["cl"]
    known = fr["cls"] == "outdoor"
    ind, w15, ref = fr["cls"] == "indoor", known & (fr["wind"] >= LB.WIND_MPH), known & (fr["wind"] < LB.WIND_MPH)
    k = ok & (ind | w15 | ref)
    b, V = _ols(np.column_stack([np.ones(k.sum()), p[k], ind[k].astype(float), w15[k].astype(float)]), y[k], cl[k])
    return {"d": float(b[2]), "z": float(b[2] / V[2, 2] ** 0.5), "rows": int((ok & ind).sum()),
            "rb_mae": float(np.abs((y - p)[fr["ok"]]).mean()), "rb_rows": int(fr["ok"].sum()), "served": p, "ok": fr["ok"]}


def _stack(frames):
    import numpy as np
    keys = ("y", "median", "mean", "role", "roof", "season", "week", "tg", "game")
    return {k: np.concatenate([f[k] for f in frames]) for k in keys}


def _coef(F, m, flags, cl="tg"):
    """d and z for each flag in points on [1, served mean, role intercepts, flags] over rows m."""
    import numpy as np
    roles = [r for r in ROLES if (F["role"][m] == r).any()]
    cols = [np.ones(m.sum()), F["mean"][m]] + [(F["role"][m] == r).astype(float) for r in roles[1:]]
    j0 = len(cols)
    X = np.column_stack(cols + [f[m].astype(float) for f in flags])
    b, V = _ols(X, F["y"][m], F[cl][m])
    return b[j0:], V[j0:, j0:], float(b[1])


def _stat(F, m):
    """Raw numbers for a set of rows: the mean's leftover and its clustered z, the ratio, squared error and MAE of the
    mean, the above-rate and MAE of the served median."""
    import numpy as np
    n = int(m.sum())
    if n < 5:
        return {"rows": n}
    y, mu, md = F["y"][m], F["mean"][m], F["median"][m]
    res = y - mu
    b, V = _ols(np.ones((n, 1)), res, F["tg"][m])
    return {"rows": n, "mean_leftover": float(b[0]), "mean_leftover_z": float(b[0] / V[0, 0] ** 0.5) if V[0, 0] > 0 else None,
            "ratio": float(y.sum() / mu.sum()), "mse_mean": float((res ** 2).mean()), "rmse_mean": float((res ** 2).mean() ** 0.5),
            "mae_mean": float(np.abs(res).mean()), "mae_median": float(np.abs(y - md).mean()),
            "above_rate_median": float((y > md).mean()), "avg_points": float(y.mean()), "avg_mean": float(mu.mean())}


def _cell(F, m):
    """One gate cell: indoor against outdoor inside rows m (known roof only)."""
    import numpy as np
    ind = np.isin(F["roof"], INDOOR)
    known = m & (F["roof"] != "")
    out = {"rows": int(known.sum()), "indoor_rows": int((known & ind).sum()), "outdoor_rows": int((known & ~ind).sum())}
    if out["indoor_rows"] < 20 or out["outdoor_rows"] < 20:
        return {**out, "d": None, "z": None}
    b, V, slope = _coef(F, known, [ind])
    bg, Vg, _ = _coef(F, known, [ind], cl="game")
    out.update(d=float(b[0]), se=float(V[0, 0] ** 0.5), z=float(b[0] / V[0, 0] ** 0.5), slope_on_mean=slope,
               z_game_clusters=float(bg[0] / Vg[0, 0] ** 0.5))
    return out


def _beside(F, m):
    """Never a gate: dome and closed as separate flags and their difference; open against outdoors; raw numbers per
    roof class."""
    import numpy as np
    roof = F["roof"]
    known = m & (roof != "")
    out = {"roof": {r: _stat(F, m & (roof == r)) for r in ROOFS}, "indoor": _stat(F, known & np.isin(roof, INDOOR)),
           "outdoor": _stat(F, known & np.isin(roof, OUTDOOR)), "unknown_roof_rows": int((m & (roof == "")).sum())}
    for r in ROOFS:
        out["roof"][r]["thin"] = out["roof"][r]["rows"] < THIN_ROWS
    dm, clo = roof == "dome", roof == "closed"
    if (known & dm).sum() >= 20 and (known & clo).sum() >= 20:
        b, V, _ = _coef(F, known, [dm, clo])
        sd = (V[0, 0] + V[1, 1] - 2 * V[0, 1]) ** 0.5
        out["dome"] = {"d": float(b[0]), "z": float(b[0] / V[0, 0] ** 0.5), "rows": int((known & dm).sum())}
        out["closed"] = {"d": float(b[1]), "z": float(b[1] / V[1, 1] ** 0.5), "rows": int((known & clo).sum())}
        out["dome_minus_closed"] = {"d": float(b[0] - b[1]), "z": float((b[0] - b[1]) / sd) if sd > 0 else None}
    o = known & np.isin(roof, OUTDOOR)
    op = roof == "open"
    if (o & op).sum() >= 20:
        b, V, _ = _coef(F, o, [op])
        out["open_vs_outdoors"] = {"d": float(b[0]), "z": float(b[0] / V[0, 0] ** 0.5), "rows": int((o & op).sum())}
    return out


def _ledger_check(frames):
    """Frozen mean_pts on the private ledger (origin/ledger, 2026 weeks 12-16: the owner's roster, own_model "blend")
    against the rebuilt mean for the same player-weeks. The live mean also carries layers this frame does not
    rebuild (triggered recency, the high-line lift is median only) and the live export, so a loose match is expected."""
    import json
    import subprocess
    import numpy as np
    idx = {}
    for f in frames:
        for k, mu, md in zip(f["key"], f["mean"], f["median"]):
            idx[str(k)] = (float(mu), float(md))
    import csv
    with (ROOT / ".cache" / "db_playerids.csv").open(newline="") as fh:      # DynastyProcess: Sleeper id -> gsis id
        ids = {r["sleeper_id"]: r["gsis_id"] for r in csv.DictReader(fh)}
    rows = []
    for w in range(1, 19):
        r = subprocess.run(["git", "-C", str(ROOT), "show", f"origin/ledger:2026/week_{w:02d}.json"], capture_output=True)
        if r.returncode:
            continue
        for pid, p in (json.loads(r.stdout).get("players") or {}).items():
            if p.get("pos") in POSITIONS and p.get("own_model") == "blend" and p.get("mean_pts") is not None:
                hit = idx.get(f"2026|{w}|{ids.get(str(pid))}")
                if hit and p.get("healthy_pts") is not None:
                    rows.append((float(p["mean_pts"]), hit[0], float(p["healthy_pts"]), hit[1]))
    if not rows:
        return {"rows": 0, "note": "no ledger player-week matched the frame"}
    a = np.array(rows)
    return {"rows": len(rows), "mean_abs_diff_mean": float(np.abs(a[:, 0] - a[:, 1]).mean()),
            "mean_diff_mean": float((a[:, 0] - a[:, 1]).mean()), "corr_mean": float(np.corrcoef(a[:, 0], a[:, 1])[0, 1]),
            "mean_abs_diff_median": float(np.abs(a[:, 2] - a[:, 3]).mean()),
            "ledger_mean_minus_median": float((a[:, 0] - a[:, 2]).mean()), "frame_mean_minus_median": float((a[:, 1] - a[:, 3]).mean())}


def _rnd(o):
    if isinstance(o, float):
        return round(o, 4)
    if isinstance(o, dict):
        return {str(k): _rnd(v) for k, v in o.items()}
    return [_rnd(v) for v in o] if isinstance(o, (list, tuple)) else o


def measure() -> dict:
    import json
    import numpy as np
    frames = [_frame(pos) for pos in POSITIONS]
    F = _stack(frames)
    # ---- sanity, before any cell is read ----
    lb = _lead_backs_sanity()
    rb = frames[0]
    same_median = bool(np.allclose(lb["served"][lb["ok"]], rb["all_median"]))
    sanity = {"rb_median_mae": float(np.abs(rb["all_y"] - rb["all_median"]).mean()), "rb_mae_band": list(RB_MAE_BAND),
              "rb_frame_equals_lead_backs_frame": same_median,
              "lead_backs_indoor_lead_mean_given_median": {"d": lb["d"], "z": lb["z"], "rows": lb["rows"], "target": list(LB_TARGET)}}
    sanity["holds"] = bool(RB_MAE_BAND[0] <= sanity["rb_median_mae"] <= RB_MAE_BAND[1] and same_median
                           and abs(lb["d"] - LB_TARGET[0]) < 0.01 and abs(lb["z"] - LB_TARGET[1]) < 0.06)
    frame = {"mat": str(MAT_DIR), "wf": f"origin/blend-train {WF_REF} wf/<POS>.json.gz", "positions": {}}
    for f in frames:
        res = f["y"] - f["mean"]
        thru = int(f["week"][f["season"] == 2026].max())
        frame["positions"][f["pos"]] = {
            "fields_version": f["fields"], "served_rows": f["n_ok"], "missing_champion_mean": f["n_no_champ_mean"],
            "rows": int(len(f["y"])), "unknown_roof": int((f["roof"] == "").sum()), "through_week_2026": thru,
            "median_mae_served_rows": float(np.abs(f["all_y"] - f["all_median"]).mean()),
            "median_mae": float(np.abs(f["y"] - f["median"]).mean()), "mean_mae": float(np.abs(res).mean()),
            "mean_rmse": float((res ** 2).mean() ** 0.5), "mean_leftover": float(res.mean()),
            "ratio": float(f["y"].sum() / f["mean"].sum()),
            "champion_mean_mse": float(((f["y"] - f["cmean"]) ** 2).mean()), "mean_mse": float((res ** 2).mean()),
            "avg_lean_weight": float(f["lw"].mean()),
            "mean_leftover_by_season": {str(s): float(res[f["season"] == s].mean()) for s in TARGETS}}
    print("sanity", json.dumps(_rnd(sanity)))
    print("frame", json.dumps(_rnd(frame["positions"]), indent=1))
    if not sanity["holds"]:
        raise SystemExit("sanity does not hold: stop before any cell is read")
    # ---- the gate ----
    masks = {r: F["role"] == r for r in ROLES}
    masks.update({g: np.isin(F["role"], rs) for g, rs in GROUPS.items()})
    cells, open_cells = {}, []
    for c in GATE_CELLS:
        v = _cell(F, masks[c])
        v["by_season"] = {str(s): _cell(F, masks[c] & (F["season"] == s)) for s in TARGETS}
        sg = 1 if (v["d"] or 0) > 0 else -1
        v["seasons_with_sign"] = sum(1 for s in v["by_season"].values() if s["d"] is not None and s["d"] * sg > 0)
        v["thin"] = v["indoor_rows"] < THIN_ROWS
        v["open"] = bool(v["z"] is not None and abs(v["z"]) >= GATE_Z and not v["thin"] and v["seasons_with_sign"] >= GATE_SEASONS)
        v["beside"] = _beside(F, masks[c])
        v["beside"]["by_season"] = {str(s): {"indoor": _stat(F, masks[c] & (F["season"] == s) & np.isin(F["roof"], INDOOR)),
                                             "outdoor": _stat(F, masks[c] & (F["season"] == s) & np.isin(F["roof"], OUTDOOR)),
                                             "dome": _stat(F, masks[c] & (F["season"] == s) & (F["roof"] == "dome")),
                                             "closed": _stat(F, masks[c] & (F["season"] == s) & (F["roof"] == "closed"))}
                                    for s in TARGETS}
        cells[c] = v
        if v["open"]:
            open_cells.append(c)
    role_open = [c for c in ROLES if c in open_cells]
    if role_open:
        target, rule = role_open, "the union of the open role cells"
    elif "rb_all" in open_cells:
        target, rule = list(GROUPS["rb_all"]), "no role cell open, rb_all open: every RB"
    elif "all" in open_cells:
        target, rule = list(ROLES), "only `all` open: RB+WR+TE"
    else:
        target, rule = [], "no cell open: stop, nothing is scored or wired"
    out = {"open": open_cells, "target_set": target, "target_rule": rule, "gate_z": GATE_Z, "gate_seasons": GATE_SEASONS,
           "thin_rows": THIN_ROWS, "expected_open_by_chance": round(len(GATE_CELLS) * 0.0455, 2), "sanity": sanity,
           "frame": frame, "cells": cells,
           "missing": {f["pos"]: {"no_champion_mean": f["n_no_champ_mean"], "unknown_roof": int((f["roof"] == "").sum())} for f in frames},
           "clusters": "team-game (season-week-team), as registered; z_game_clusters (both teams of a game in one cluster) beside it",
           "ledger_check": _ledger_check(frames) if "--ledger" in sys.argv else "not run"}
    out = _rnd(json.loads(json.dumps(out, default=float)))
    RUNS.mkdir(parents=True, exist_ok=True)
    GATE_FILE.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    for c in GATE_CELLS:
        v = out["cells"][c]
        print(f"{c:9s} in {v['indoor_rows']:5d} out {v['outdoor_rows']:5d} d {v['d']:+.3f} z {v['z']:+.2f} (game cl {v['z_game_clusters']:+.2f})"
              f" seasons {v['seasons_with_sign']}/6 {'OPEN' if v['open'] else 'closed'}")
    print("open:", open_cells or "none", "| T:", target or "none", "| ledger:", out["ledger_check"])
    if "--record" in sys.argv:
        keep = ("rows", "indoor_rows", "outdoor_rows", "d", "se", "z", "z_game_clusters", "seasons_with_sign", "thin", "open")
        P.Registry(REG).record(IDEA, "mean_gate", {
            "summary": ("open: " + ", ".join(open_cells) + "; T = " + ", ".join(target)) if open_cells
            else "no cell open: stopped at the gate, nothing scored or wired",
            "open": open_cells, "target_set": target, "target_rule": rule, "sanity": out["sanity"],
            "cells": {c: {**{q: out["cells"][c].get(q) for q in keep},
                          "by_season": {s: {"d": x.get("d"), "z": x.get("z"), "indoor_rows": x.get("indoor_rows")}
                                        for s, x in out["cells"][c]["by_season"].items()}} for c in GATE_CELLS},
            "frame": {p: {q: x[q] for q in ("rows", "served_rows", "missing_champion_mean", "median_mae", "mean_mae", "mean_rmse",
                                            "mean_leftover")} for p, x in out["frame"]["positions"].items()},
            "gate_file": "reports/runs/indoor-mean/t1-gate.json"})
        print("recorded mean_gate")
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "register":
        register()
    elif cmd == "champ":
        champ_mean(sys.argv[2])
    elif cmd == "measure":
        measure()
    else:
        raise SystemExit("score is written by task T2")
