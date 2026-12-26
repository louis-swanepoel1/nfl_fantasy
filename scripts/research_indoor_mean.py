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
# The version 21 matrices: the weekly training job's own (scripts/dev/train_weekly.py, `--root .cache/blend/mat`, on a
# tree whose own_model.FIELDS_VERSION is 21). INDOOR_MEAN_MAT, INDOOR_MEAN_WORK and INDOOR_MEAN_SIM point the three
# scratch inputs elsewhere; without the matrices the committed frame pack (FRAME_PACK, `pack`) is read instead.
import os as _os
MAT_DIR = Path(_os.environ.get("INDOOR_MEAN_MAT") or SCRATCH / "wrcarry_on" / "arms" / "WRC21" / ".cache" / "blend" / "mat")
FRAME_PACK = RUNS / "frame_v21.npz"                # every array _frame returns, 2021-26, written by `pack`
WF_REF = "ca55a27d"                                # origin/blend-train, "Blend exports as of 2026 week 16"
WORK = Path(_os.environ.get("INDOOR_MEAN_WORK") or SCRATCH / "indoormean")                      # the series and the champion-mean arrays (scratch only)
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


_PACK_SCALARS = ("pos", "n_ok", "n_no_champ_mean", "fields")


def pack() -> None:
    """Write every array `_frame` returns to FRAME_PACK, so `score` and `params` re-run from committed inputs when
    the scratch matrices and champion-mean arrays are gone. Text columns are stored as text, never pickled."""
    import json
    import numpy as np
    out, meta = {}, {}
    for pos in POSITIONS:
        f = _frame_build(pos)
        meta[pos] = {"scalars": {k: f[k] for k in _PACK_SCALARS}, "text": [], "ev": sorted(f["ev"])}
        for k, v in list(f.items()) + [("ev/" + c, x) for c, x in f["ev"].items()]:
            if k in _PACK_SCALARS or k == "ev":
                continue
            v = np.asarray(v)
            if v.dtype == object:
                assert all(isinstance(x, str) for x in v), (pos, k)
                meta[pos]["text"].append(k)
                v = v.astype(str)
            out[f"{pos}/{k}"] = v
    out["meta"] = np.array(json.dumps({"mat": "own_model FIELDS_VERSION 21 matrices", "wf": WF_REF, "pos": meta},
                                      sort_keys=True))
    np.savez_compressed(FRAME_PACK, **out)
    for pos in POSITIONS:                                  # the pack must give back the built frame exactly
        a, b = _frame_build(pos), _frame_pack(pos)
        assert set(a) == set(b), pos
        for k in a:
            if k == "ev":
                assert all(np.array_equal(a[k][c], b[k][c], equal_nan=True) for c in a[k]) and set(a[k]) == set(b[k])
            elif k in _PACK_SCALARS:
                assert a[k] == b[k], (pos, k)
            elif np.asarray(a[k]).dtype == object:
                assert b[k].dtype == object and list(a[k]) == list(b[k]), (pos, k)
            else:
                assert a[k].dtype == b[k].dtype and np.array_equal(a[k], b[k], equal_nan=a[k].dtype.kind == "f"), (pos, k)
    print("pack", FRAME_PACK, FRAME_PACK.stat().st_size, "bytes; round trip exact")


def _frame_pack(pos):
    import json
    import numpy as np
    z = np.load(FRAME_PACK, allow_pickle=False)
    m = json.loads(str(z["meta"]))["pos"][pos]
    f = dict(m["scalars"])
    f["ev"] = {c: z[f"{pos}/ev/{c}"] for c in m["ev"]}
    for k in z.files:
        if k.startswith(pos + "/") and not k.startswith(pos + "/ev/"):
            n = k.split("/", 1)[1]
            f[n] = z[k].astype(object) if n in m["text"] else z[k]
    return f


def _frame(pos):
    """The built frame when the matrices are there (and INDOOR_MEAN_FRAME is not "pack"), else the committed pack."""
    if _os.environ.get("INDOOR_MEAN_FRAME") != "pack" and (MAT_DIR / f"mat_{pos}.npz").exists():
        return _frame_build(pos)
    print("frame", pos, "from", FRAME_PACK, flush=True)
    return _frame_pack(pos)


def _frame_build(pos):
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
                all_y=M.y[ok], all_median=fr["served"][ok], team=np.array(M.team, dtype=object)[has],
                ev={c: x[has] for c, x in cols.items()})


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


# ---- task T2: the registered primary and diagnostics (functions only; every constant above is frozen) ----
SCORE_FILE = RUNS / "t2-score.json"
CLOSE_PTS = 2.0                                    # close pairs: medians within 2 points (dev/rainx.CLOSE)
G_GRID = tuple(round(-0.10 + 0.01 * i, 2) for i in range(26))      # the constant-g curve: -0.10 .. +0.15
ADD_CLIP = 1.5
SIM_CACHE = Path(_os.environ.get("INDOOR_MEAN_SIM") or SCRATCH / "rangespread")                # sim_matchups_<season>_<week>.json, 2023-26 (read only)
PREGAME = ROOT / ".cache" / "checkdown" / "sim_proj_pregame.json"   # sim_fit.pregame_projections' file (read only)
BRIER_N = 5000


def _t2_frame():
    import numpy as np
    frames = [_frame(pos) for pos in POSITIONS]
    F = _stack(frames)
    F["pos"] = np.concatenate([np.full(len(f["y"]), f["pos"], dtype=object) for f in frames])
    F["key"] = np.concatenate([f["key"] for f in frames])
    F["team"] = np.concatenate([f["team"] for f in frames])
    for c in ("qb_good_delta", "q_swap", "om_newqb", "om_ret"):
        F["ev_" + c] = np.concatenate([f["ev"].get(c, np.full(len(f["y"]), np.nan)) for f in frames])
    known = F["roof"] != ""
    F = {k: v[known] for k, v in F.items()}
    F["t"] = F["season"].astype(int) * 100 + F["week"].astype(int)
    return F


def _cse(d, cl):
    """Mean of d and its SE with clusters cl (dev/rainx.paired's form)."""
    import numpy as np
    n = len(d)
    if n == 0:
        return 0.0, None
    u, inv = np.unique(cl, return_inverse=True)
    sums = np.bincount(inv, weights=d - d.mean())
    se = float((sums ** 2).sum()) ** 0.5 / n * (len(u) / max(len(u) - 1, 1)) ** 0.5
    return float(d.mean()), se


def _pair(F, new, m):
    """The paired comparison of the control mean and `new` on rows m, squared error, team-game clusters."""
    y, a = F["y"][m], F["mean"][m]
    ea, eb = (y - a) ** 2, (y - new[m]) ** 2
    g, se = _cse(ea - eb, F["tg"][m])
    n = int(m.sum())
    return {"gain": g, "se": se, "z": (g / se if se else 0.0), "n": n, "gain_1e6": g * 1e6, "se_1e6": (se or 0.0) * 1e6,
            "mae_a": float(ea.mean()) if n else None,
            "mae_b": float(eb.mean()) if n else None, "pct": (g / float(ea.mean()) if n and ea.mean() else None)}


def _paired(F, new):
    import numpy as np
    per = {int(s): _pair(F, new, F["season"] == s) for s in TARGETS}
    return per, _pair(F, new, np.ones(len(F["y"]), bool))


def _earlier(F, tm, a, b, vals):
    """For every week t of the frame: sums over EARLIER rows (t' < t) of tm & a and tm & b. vals: {name: array}.
    Returns (weeks, {name_in, name_out: array over weeks}), n_in and n_out included."""
    import numpy as np
    ts, inv = np.unique(F["t"], return_inverse=True)
    out = {}
    for tag, m in (("in", tm & a), ("out", tm & b)):
        w = m.astype(float)
        for name, v in {"n": np.ones(len(w)), **vals}.items():
            tot = np.bincount(inv, weights=w * v, minlength=len(ts))
            out[f"{name}_{tag}"] = np.concatenate([[0.0], np.cumsum(tot)[:-1]])     # exclusive: earlier weeks only
    return ts, inv, out


def _shrink(n, k):
    import numpy as np
    return np.where(n + k > 0, n / np.maximum(n + k, 1e-9), 0.0)


def _g_series(F, tm, ind, outd, k, form="mult", flat=False):
    """g (or the additive a) for every week of the frame, from earlier graded target rows only."""
    import numpy as np
    ts, inv, E = _earlier(F, tm, ind, outd, {"y": F["y"], "m": F["mean"]})
    if flat:                                    # one value a season: the first week's (every earlier season, none of this one)
        first = {}
        for i, t in enumerate(ts):
            first.setdefault(int(t) // 100, i)
        idx = np.array([first[int(t) // 100] for t in ts])
        E = {q: v[idx] for q, v in E.items()}
    ready = (E["n_in"] >= MIN_IN) & (E["n_out"] >= MIN_OUT)
    with np.errstate(divide="ignore", invalid="ignore"):
        if form == "mult":
            raw = (E["y_in"] / E["m_in"]) / (E["y_out"] / E["m_out"]) - 1.0
            g = np.clip(_shrink(E["n_in"], k) * raw, -CLIP, CLIP)
        else:
            raw = (E["y_in"] - E["m_in"]) / E["n_in"] - (E["y_out"] - E["m_out"]) / E["n_out"]
            g = np.clip(_shrink(E["n_in"], k) * raw, -ADD_CLIP, ADD_CLIP)
    g = np.where(ready & np.isfinite(g), g, 0.0)
    return ts, inv, g, {"raw": np.where(ready & np.isfinite(raw), raw, np.nan), "n_in": E["n_in"], "n_out": E["n_out"]}


def _lift(F, tm, ind, outd, k, form="mult", flat=False):
    import numpy as np
    ts, inv, g, info = _g_series(F, tm, ind, outd, k, form, flat)
    gr = g[inv]
    hit = tm & ind
    new = np.where(hit, np.maximum(F["mean"] * (1 + gr) if form == "mult" else F["mean"] + gr, 0.0), F["mean"])
    return new, {"ts": ts, "g": g, **info}


def _ratio_se(F, m):
    """R = sum(points)/sum(mean) on rows m and its delta-method SE, team-game clusters."""
    import numpy as np
    y, mu = F["y"][m], F["mean"][m]
    R = y.sum() / mu.sum()
    _, inv = np.unique(F["tg"][m], return_inverse=True)
    s = np.bincount(inv, weights=y - R * mu)
    return float(R), float((s ** 2).sum() ** 0.5 / mu.sum())


def _per_role(F, roles, ind, outd, k):
    """k600 with a separate g for each open role cell, kept separate only in weeks where the two roles' raw gaps
    (earlier rows) differ by 2 SE of the difference (delta-method SEs, team-game clusters, the roles taken as
    independent) and each role has its own 300 indoor / 600 outdoor earlier rows; else the one pooled g."""
    import numpy as np
    tm = np.isin(F["role"], roles)
    ts, inv, gp, _ = _g_series(F, tm, ind, outd, k)
    g_role = {r: gp.copy() for r in roles}
    split = np.zeros(len(ts), bool)
    if len(roles) == 2:
        for i, t in enumerate(ts):
            e = F["t"] < t
            st = {}
            for r in roles:
                a, b = e & (F["role"] == r) & ind, e & (F["role"] == r) & outd
                if a.sum() < MIN_IN or b.sum() < MIN_OUT:
                    st = None
                    break
                (ri, si), (ro, so) = _ratio_se(F, a), _ratio_se(F, b)
                q = ri / ro
                st[r] = (q - 1.0, q * ((si / ri) ** 2 + (so / ro) ** 2) ** 0.5, int(a.sum()))
            if not st:
                continue
            (r1, s1, _), (r2, s2, _) = st[roles[0]], st[roles[1]]
            if abs(r1 - r2) >= 2.0 * (s1 ** 2 + s2 ** 2) ** 0.5:
                split[i] = True
                for r in roles:
                    raw, _, n = st[r]
                    g_role[r][i] = float(np.clip(n / (n + k) * raw, -CLIP, CLIP))
    new = F["mean"].copy()
    for r in roles:
        hit = (F["role"] == r) & ind
        new[hit] = np.maximum(F["mean"][hit] * (1 + g_role[r][inv][hit]), 0.0)
    return new, {"ts": ts, "g_role": g_role, "split": split}


def _g_by_season(ts, g):
    import numpy as np
    out = {}
    for s in TARGETS:
        m = (ts // 100) == s
        if m.any():
            x = g[m]
            out[str(s)] = {"first": float(x[0]), "last": float(x[-1]), "mean": float(np.mean(x)), "min": float(np.min(x)),
                           "max": float(np.max(x)), "weeks_lifted": int((x != 0).sum()), "weeks": int(m.sum())}
    return out


def _miss(F, new, m):
    import numpy as np
    out = {"rows": int(m.sum())}
    for tag, mu in (("before", F["mean"]), ("after", new)):
        r = F["y"][m] - mu[m]
        out[tag] = {"mae": float(np.abs(r).mean()), "rmse": float((r ** 2).mean() ** 0.5), "leftover": float(r.mean()),
                    "ratio": float(F["y"][m].sum() / mu[m].sum())}
    return out


def _pick_right(F, num, touch=None):
    """Close pairs: same season, week and position, served medians within CLOSE_PTS; right = the one `num` ranks
    higher scored more (a tie in either counts half). Returns (rate, pairs, the picks as an array)."""
    import numpy as np
    hit, tot, picks = 0.0, 0, []
    grp = np.array([f"{t}|{p}" for t, p in zip(F["t"], F["pos"])], dtype=object)
    order = np.argsort(grp, kind="stable")
    bounds = np.flatnonzero(np.r_[True, grp[order][1:] != grp[order][:-1], True])
    for a, b in zip(bounds[:-1], bounds[1:]):
        m = order[a:b]
        if len(m) < 2:
            continue
        i, j = np.triu_indices(len(m), 1)
        i, j = m[i], m[j]
        c = np.abs(F["median"][i] - F["median"][j]) <= CLOSE_PTS
        if touch is not None:
            c &= touch[i] | touch[j]
        i, j = i[c], j[c]
        dn, dy = np.sign(num[i] - num[j]), np.sign(F["y"][i] - F["y"][j])
        hit += float(np.where((dn == 0) | (dy == 0), 0.5, (dn == dy).astype(float)).sum())
        tot += len(i)
        picks.append(dn)
    return (hit / tot if tot else None), int(tot), (np.concatenate(picks) if picks else np.zeros(0))


def _readings(F, hit, picked_k, g_now):
    """derivation_protocol section 1 for one constant g on the rows `hit` (indoor target rows): the nested
    walk-forward pick, the pooled optimum with a team-game bootstrap interval, the plateau centre."""
    import numpy as np
    y, mu, tg, se_ = F["y"][hit], F["mean"][hit], F["tg"][hit], F["season"][hit]
    gains = np.array([((y - mu) ** 2 - (y - mu * (1 + g)) ** 2) for g in G_GRID])      # grid x rows
    tot = gains.mean(axis=1)
    best = int(np.argmax(tot))
    within = []
    for i, g in enumerate(G_GRID):
        d, s = _cse(gains[best] - gains[i], tg)
        if i == best or (s and d <= s):
            within.append(g)
    nested = {}
    for s in TARGETS:
        e = se_ < s
        nested[str(s)] = 0.0 if not e.any() else float(G_GRID[int(np.argmax(gains[:, e].sum(axis=1)))])
    nest_gain = np.concatenate([gains[G_GRID.index(round(nested[str(s)], 2))][se_ == s] if nested[str(s)] else
                                np.zeros(int((se_ == s).sum())) for s in TARGETS])
    nest_tg = np.concatenate([tg[se_ == s] for s in TARGETS])
    ng, nse = _cse(nest_gain, nest_tg)
    u, inv = np.unique(tg, return_inverse=True)
    num, den = np.bincount(inv, weights=mu * (y - mu)), np.bincount(inv, weights=mu * mu)
    opt = float(num.sum() / den.sum())
    rng = np.random.default_rng(7)
    idx = rng.integers(0, len(u), size=(1000, len(u)))
    bs = num[idx].sum(axis=1) / den[idx].sum(axis=1)
    return {"rows": int(hit.sum()), "grid": list(G_GRID), "curve_gain": [float(x) for x in tot],
            "grid_best": float(G_GRID[best]), "grid_edge_is_best": bool(best in (0, len(G_GRID) - 1)),
            "nested_pick_by_season": nested, "nested_pick_for_2026": nested["2026"],
            "nested_gain": {"gain": ng, "se": nse, "z": (ng / nse if nse else 0.0)},
            "pooled_optimum": opt, "bootstrap_95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
            "bootstrap_se": float(bs.std()), "bootstrap": bs,
            "plateau": [float(min(within)), float(max(within))], "plateau_centre": float(np.median(within)),
            "registered_form": {"k_for_2026": picked_k, "g_latest_week": g_now},
            "control_zero_in_interval": bool(np.percentile(bs, 2.5) <= 0 <= np.percentile(bs, 97.5))}


def _range_cover(F, new, hit):
    """Share of rows inside the card's p10-p90 (sim.published_range on the mean, shown = the served median, expected
    to play), before and after. Read only."""
    import numpy as np
    import sim
    params, rp = sim._params(None), sim.load_range_params()
    out = {}
    for tag, mu in (("before", F["mean"]), ("after", new)):
        ins = lo = hi = n = 0
        wid = 0.0
        for i in np.where(hit)[0]:
            r = sim.published_range(str(F["pos"][i]), float(mu[i]), 1.0, params, rp, shown=float(F["median"][i]))
            if not r:
                continue
            n += 1
            ins += r["p10"] <= F["y"][i] <= r["p90"]
            lo += F["y"][i] < r["p10"]
            hi += F["y"][i] > r["p90"]
            wid += r["p90"] - r["p10"]
        out[tag] = {"rows": n, "inside": ins / max(n, 1), "below_p10": lo / max(n, 1), "above_p90": hi / max(n, 1),
                    "avg_width": wid / max(n, 1)}
    return out


def _team_total(F, new, hit):
    """The registered fallback (run beside the Brier companion too): team-weeks with an indoor target player,
    actual minus the sum of means over the team's graded RB/WR/TE rows, before and after."""
    import numpy as np
    u, inv = np.unique(F["tg"], return_inverse=True)
    has = np.bincount(inv, weights=hit.astype(float)) > 0
    ya, a, b = (np.bincount(inv, weights=v)[has] for v in (F["y"], F["mean"], new))
    d = (ya - a) ** 2 - (ya - b) ** 2
    se = float(d.std(ddof=1) / len(d) ** 0.5)
    return {"team_weeks": int(has.sum()), "bias_before": float((ya - a).mean()), "bias_after": float((ya - b).mean()),
            "bias_se": float((ya - a).std(ddof=1) / len(d) ** 0.5),
            "sq_err_before": float(((ya - a) ** 2).mean()), "sq_err_after": float(((ya - b) ** 2).mean()),
            "gain": float(d.mean()), "se": se, "z": float(d.mean() / se) if se else 0.0,
            "bias_toward_zero": bool(abs((ya - b).mean()) <= abs((ya - a).mean()))}


def _brier_companion(g_of, target_pos, indoor_roofs):
    """Weekly matchup win-odds Brier through sim.py, sim_fit.brier's method (lineups from the league's matchups,
    sim.fit on rows before the week with the live spread and lineup_dnp_factor, simulate_matchup seed 7), the
    control means against the lifted ones on the same draws and the same fitted parameters, paired by matchup.
    The lift: every row of a target position whose team plays under an indoor roof that week, proj x (1 + g(week))."""
    import csv
    import json
    import sim
    import sim_fit as SF

    def cached(path, name, max_age=None):                                   # no network: caches only
        for d in (SIM_CACHE, ROOT / ".cache"):
            f = d / f"sim_{name}.json"
            if f.exists():
                return json.loads(f.read_text())
        raise FileNotFoundError(name)
    SF.sleeper_json = cached
    raw = SF.load_rows()
    proj = json.loads(PREGAME.read_text())
    SF.check_pregame(proj["proj"])
    rows = SF.attach(raw, proj["proj"], SF.reserve_status())
    roof = {}
    with (ROOT / ".cache" / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            if g.get("game_type") == "REG":
                for t in (g["home_team"], g["away_team"]):
                    roof[(int(g["season"]), int(g["week"]), sim.nflverse_team(t))] = (g.get("roof") or "").strip().lower()
    lifted, n_lift = [], 0
    for r in rows:
        g = g_of.get(r["season"] * 100 + r["week"], 0.0)
        if g and r["pos"] in target_pos and roof.get((r["season"], r["week"], sim.nflverse_team(r["team"]))) in indoor_roofs:
            lifted.append({**r, "proj": max(r["proj"] * (1 + g), 0.0)})
            n_lift += 1
        else:
            lifted.append(r)
    live = json.loads(sim.PARAMS_PATH.read_text())
    opp, players, scoring = SF.opponents(), SF.sleeper_players(), SF.sim_scoring()
    have = {(r["season"], r["week"]) for r in rows}
    detail, skipped = [], []
    for season in (2023, 2024, 2025, 2026):
        for w in range(2, 18):
            if (season, w) not in have:
                continue
            try:
                games = SF.league_weeks(season, [w])[w]
            except (FileNotFoundError, KeyError):
                skipped.append([season, w, "no cached league matchups"])
                continue
            params = sim.fit(rows, season, w)
            params["lineup_dnp_factor"] = live.get("lineup_dnp_factor", 1.0)
            params["spread"] = live.get("spread")
            fb = SF.sleeper_proj_points(season, w, scoring)
            arms = []
            for rr in (rows, lifted):
                by_id = {r["sleeper_id"]: r for r in rr if r["season"] == season and r["week"] == w and r.get("sleeper_id")}
                teams = {}
                for m in games:
                    lp, _ = SF.lineup_players(m, by_id, players, fb, opp, season, w)
                    teams[m["roster_id"]] = ({**m, "points": SF.team_points(m, by_id)}, lp)
                arms.append(teams)
            by_match = {}
            for rid, (m, _) in arms[0].items():
                if m.get("matchup_id"):
                    by_match.setdefault(m["matchup_id"], []).append(rid)
            for mid, rids in sorted(by_match.items()):
                if len(rids) != 2:
                    continue
                a, b = rids
                ma, mb = arms[0][a][0], arms[0][b][0]
                if not (ma.get("points") or mb.get("points")):
                    continue
                y = 1.0 if ma["points"] > mb["points"] else 0.0 if ma["points"] < mb["points"] else 0.5
                ps = [sim.simulate_matchup(t[a][1], t[b][1], None, n=BRIER_N, seed=7, params=params)["win_prob"] for t in arms]
                moved = sum(abs(x["proj"] - z["proj"]) > 1e-12 for q in (a, b) for x, z in zip(arms[0][q][1], arms[1][q][1]))
                detail.append({"season": season, "week": w, "y": y, "p_control": ps[0], "p_lifted": ps[1], "starters_lifted": int(moved)})
            print("brier", season, w, len(detail), flush=True)
    return detail, {"rows_lifted": n_lift, "skipped": skipped, "sources": proj.get("sources"),
                    "pregame_file": str(PREGAME), "matchups": str(SIM_CACHE), "sims": BRIER_N}


def _brier_stats(detail):
    import numpy as np
    out = {}
    for tag, sel in [("all", None)] + [(str(s), s) for s in (2023, 2024, 2025, 2026)]:
        d = [x for x in detail if sel is None or x["season"] == sel]
        if not d:
            continue
        y, a, b = (np.array([x[k] for x in d]) for k in ("y", "p_control", "p_lifted"))
        diff = (a - y) ** 2 - (b - y) ** 2                      # + = the lifted odds are better
        se = float(diff.std(ddof=1) / len(d) ** 0.5) if len(d) > 1 else 0.0
        out[tag] = {"matchups": len(d), "brier_control": float(((a - y) ** 2).mean()), "brier_lifted": float(((b - y) ** 2).mean()),
                    "gain": float(diff.mean()), "se": se, "z": (float(diff.mean() / se) if se else 0.0),
                    "gain_1e6": float(diff.mean()) * 1e6, "se_1e6": se * 1e6,
                    "matchups_moved": int(sum(1 for x in d if x["starters_lifted"])),
                    "max_abs_odds_move": float(np.abs(a - b).max())}
    return out


def score() -> dict:
    import json
    import numpy as np
    gate = json.loads(GATE_FILE.read_text())
    if not gate.get("open"):
        print("T2 not run: gate shut")
        return {}
    T = tuple(gate["target_set"])
    reg = P.Registry(REG)
    F = _t2_frame()
    n = len(F["y"])
    ind, outd, dome = np.isin(F["roof"], INDOOR), np.isin(F["roof"], OUTDOOR), F["roof"] == "dome"
    tm = np.isin(F["role"], T)
    hit = tm & ind
    allrows = np.ones(n, bool)
    print("rows", n, "indoor T", int(hit.sum()), "T", T, flush=True)

    # ---- the primary: k nested by season ----
    byk = {k: _lift(F, tm, ind, outd, k) for k in K_GRID}
    sse = {k: {s: float((((F["y"] - byk[k][0]) ** 2)[hit & (F["season"] == s)]).sum()) for s in TARGETS} for k in K_GRID}
    k_of, k_table = {}, {}
    for s in TARGETS:
        before = [q for q in TARGETS if q < s]
        if not before:
            k_of[s] = K_FIXED
            continue
        tot = {k: sum(sse[k][q] for q in before) for k in K_GRID}
        lo = min(tot.values())
        k_of[s] = max(k for k in K_GRID if tot[k] <= lo + 1e-9)             # ties: the larger k
        k_table[str(s)] = {str(k): round(tot[k] - tot[K_GRID[0]], 4) for k in K_GRID}
    prim = F["mean"].copy()
    g_prim = np.zeros(len(byk[K_FIXED][1]["ts"]))
    ts = byk[K_FIXED][1]["ts"]
    for s in TARGETS:
        m = F["season"] == s
        prim[m] = byk[k_of[s]][0][m]
        g_prim[(ts // 100) == s] = byk[k_of[s]][1]["g"][(ts // 100) == s]

    variants = {"indoor_mean_mult": (prim, hit, {"k_by_season": {str(s): k_of[s] for s in TARGETS}, "g_by_season": _g_by_season(ts, g_prim),
                                                 "k_choice_sq_err_vs_k0_on_earlier_seasons": k_table})}
    variants["k600"] = (byk[600][0], hit, {"g_by_season": _g_by_season(ts, byk[600][1]["g"])})
    variants["k0"] = (byk[0][0], hit, {"g_by_season": _g_by_season(ts, byk[0][1]["g"])})
    roles_open = [r for r in gate["open"] if r in ROLES]
    pr_new, pr_info = _per_role(F, roles_open, ind, outd, K_FIXED)
    variants["per_role"] = (pr_new, hit, {"weeks_kept_separate": int(pr_info["split"].sum()), "weeks": int(len(pr_info["split"])),
                                          "g_by_season": {r: _g_by_season(pr_info["ts"], g) for r, g in pr_info["g_role"].items()}})
    tm_all = np.isin(F["role"], ROLES)
    x, inf = _lift(F, tm_all, ind, outd, K_FIXED)
    variants["all_skill"] = (x, tm_all & ind, {"g_by_season": _g_by_season(inf["ts"], inf["g"])})
    tm_lead = F["role"] == "lead"
    x, inf = _lift(F, tm_lead, ind, outd, K_FIXED)
    variants["lead_only"] = (x, tm_lead & ind, {"g_by_season": _g_by_season(inf["ts"], inf["g"])})
    x, inf = _lift(F, tm, dome, outd, K_FIXED)        # closed-roof rows: not lifted, and in neither ratio
    variants["dome_only"] = (x, tm & dome, {"g_by_season": _g_by_season(inf["ts"], inf["g"]),
                                           "note": "closed-roof rows are not lifted and are in neither ratio"})
    x, inf = _lift(F, tm, ind, outd, K_FIXED, form="add")
    variants["additive"] = (x, hit, {"a_points_by_season": _g_by_season(inf["ts"], inf["g"])})
    x, inf = _lift(F, tm, ind, outd, K_FIXED, flat=True)
    variants["flat_all_weeks"] = (x, hit, {"g_by_season": _g_by_season(inf["ts"], inf["g"])})
    variants["control"] = (F["mean"].copy(), hit, {})

    base_rate, pairs, base_picks = _pick_right(F, F["median"])
    t_rate, t_pairs, _ = _pick_right(F, F["median"], touch=hit)
    results = {}
    for name, (new, sub, extra) in variants.items():
        per, pooled = _paired(F, new)
        subset = _pair(F, new, sub)
        v = P.verdict(per, subset=subset, sound=SOUND, registry_entry=reg.entry(IDEA, name))
        _, _, picks = _pick_right(F, F["median"])       # the ranking number is the median, which no variant moves
        res = {"per_season": per, "pooled_rows": pooled, "subset": subset, "verdict": v,
               "miss": {"indoor_target_rows": _miss(F, new, sub), "all_rows": _miss(F, new, allrows)},
               "rows_changed": int((np.abs(new - F["mean"]) > 1e-12).sum()),
               "median_changed_rows": 0, "pick_right_close_pairs": {"rate": base_rate, "pairs": pairs,
                                                                   "changed_picks": int((picks != base_picks).sum())},
               "team_total": _team_total(F, new, sub), **extra}
        results[name] = res
        print(f"{name:17s} pooled {v['pooled']['gain']:+.5f} z {v['pooled']['z']} pct {v['pooled']['pct']} | subset z {subset['z']:+.2f} "
              f"n {subset['n']} | {v['verdict']} path {v['path']} | seasons z " + " ".join(f"{per[s]['z']:+.2f}" for s in TARGETS), flush=True)
    assert results["control"]["pooled_rows"]["gain"] == 0.0 and all(results["control"]["per_season"][s]["gain"] == 0.0 for s in TARGETS)

    # ---- the three readings (derivation_protocol section 1), and the roles apart (section 2) ----
    read = {"T": _readings(F, hit, k_of[2026], float(g_prim[-1]))}
    for r in roles_open:
        read[r] = _readings(F, (F["role"] == r) & ind, None, None)
    if len(roles_open) == 2:
        # the same clusters cannot be resampled jointly across two row sets here: the two optima's bootstrap SEs, taken as independent
        a, b = read[roles_open[0]], read[roles_open[1]]
        sd = (a["bootstrap_se"] ** 2 + b["bootstrap_se"] ** 2) ** 0.5
        read["interaction"] = {"cells": roles_open, "difference": a["pooled_optimum"] - b["pooled_optimum"], "se": sd,
                               "z": (a["pooled_optimum"] - b["pooled_optimum"]) / sd,
                               "differs_by_2se": bool(abs(a["pooled_optimum"] - b["pooled_optimum"]) >= 2 * sd)}
    for v in read.values():
        v.pop("bootstrap", None)

    # ---- subsets (own_views' events where the frame has the columns) and the card range ----
    wk = F["week"].astype(int)
    qb = (np.nan_to_num(F["ev_q_swap"]) > 0) | (np.nan_to_num(F["ev_om_newqb"]) > 0)
    subsets = {"lead": F["role"] == "lead", "other_rb": F["role"] == "other_rb", "dome": dome, "closed": F["roof"] == "closed",
               "weeks 1-6": wk <= 6, "weeks 7-12": (wk >= 7) & (wk <= 12), "weeks 13+": wk >= 13,
               "QB change (q_swap or om_newqb)": qb, "returner (om_ret)": np.nan_to_num(F["ev_om_ret"]) > 0,
               "median 10+": F["median"] >= 10, "median under 10": F["median"] < 10}
    views = {}
    for nm in ("indoor_mean_mult", "per_role"):
        views[nm] = {}
        for lab, m in subsets.items():
            mm = hit & m
            if mm.sum() >= 20:
                c = _pair(F, variants[nm][0], mm)
                views[nm][lab] = {**{q: c[q] for q in ("gain", "se", "z", "n", "pct")}, "thin": bool(mm.sum() < THIN_ROWS),
                                  "leftover_before": float((F["y"] - F["mean"])[mm].mean()),
                                  "leftover_after": float((F["y"] - variants[nm][0])[mm].mean())}
    cover = {nm: _range_cover(F, variants[nm][0], hit) for nm in ("indoor_mean_mult", "per_role")}
    mean_rank = {"note": "never the ranking number: close pairs ranked on the MEAN instead, before and after (diagnostic)",
                 "before": _pick_right(F, F["mean"], touch=hit)[0], "after": _pick_right(F, prim, touch=hit)[0], "pairs": t_pairs}

    # ---- the companion: matchup win-odds Brier through the sim ----
    comp = {}
    if "--no-brier" not in sys.argv:
        for nm, g, roofs in (("indoor_mean_mult", g_prim, INDOOR),):
            detail, info = _brier_companion({int(t): float(x) for t, x in zip(ts, g)}, ("RB",) if set(T) <= {"lead", "other_rb"} else
                                            tuple(p for p in POSITIONS), roofs)
            comp[nm] = {**info, "stats": _brier_stats(detail), "detail": detail}
    out = {"target_set": list(T), "rows": n, "indoor_target_rows": int(hit.sum()), "results": results, "readings": read,
           "views": views, "card_range": cover, "pick_right": {"all_close_pairs": {"rate": base_rate, "pairs": pairs},
                                                               "pairs_with_an_indoor_target_row": {"rate": t_rate, "pairs": t_pairs},
                                                               "changed_picks": 0, "ranked_on_mean_instead": mean_rank},
           "companion": comp, "close_pts": CLOSE_PTS}
    b = (comp.get("indoor_mean_mult") or {}).get("stats", {}).get("all")
    pv = results["indoor_mean_mult"]["verdict"]
    comp_ok = bool(b and b["z"] >= BRIER_Z)
    out["decision"] = {"verdict": pv["verdict"], "path": pv["path"], "adopt": pv["adopt"], "companion_z": b and b["z"],
                       "companion_holds": comp_ok, "pass": bool(pv["adopt"] and comp_ok)}
    out = _rnd(json.loads(json.dumps(out, default=float)))
    for nm in comp:
        out["companion"][nm]["detail"] = [{**d, "p_control": round(d["p_control"], 4), "p_lifted": round(d["p_lifted"], 4)}
                                          for d in out["companion"][nm]["detail"]]
    SCORE_FILE.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print("decision", out["decision"])
    if "--record" in sys.argv:
        for name in variants:
            r = out["results"][name]
            v = r["verdict"]
            rec = {"summary": f"{v['verdict']}" + (f" ({v['path']})" if v["path"] else "") + f": pooled {v['pooled']['gain']:+.4f} sq err "
                   f"(z {v['pooled']['z']}), indoor target rows z {r['subset']['z']}",
                   "per_season": r["per_season"], "pooled": v["pooled"], "pooled_rows": r["pooled_rows"], "subset": r["subset"],
                   "verdict": v, "miss": r["miss"], "pick_right_close_pairs": r["pick_right_close_pairs"], "team_total": r["team_total"],
                   **{q: r[q] for q in r if q.startswith(("g_by", "k_by", "a_points", "weeks", "note"))},
                   "score_file": "reports/runs/indoor-mean/t2-score.json"}
            if name == "indoor_mean_mult":
                rec["companion"] = out["companion"].get(name, {}).get("stats")
                rec["decision"] = out["decision"]
                rec["readings"] = out["readings"]["T"]
            P.Registry(REG).record(IDEA, name, rec)
        print("recorded", ", ".join(variants))
    return out


# ---- review: the form the live layer runs, scored and recorded (post hoc, never adoptable) ----
LIVE_FORM = "live_dome_rows"
LIVE_FORM_SPEC = ("POST-HOC diagnostic, registered by the project manager AFTER T2's results were seen; never adoptable. "
                  "The form scripts/indoor_mean.py runs: the primary's own walk-forward g (nested k, R_in over dome and "
                  "closed rows), applied to fixed-dome T rows only (a closed retractable roof is not known before "
                  "kickoff). Scored as the primary is: squared error of the mean, paired, team-game clusters, "
                  "protocol.verdict; subset = dome T rows.")
LIVE_FORM_FILE = RUNS / "pm-live-form.json"


def live_form() -> dict:
    import json
    import numpy as np
    gate = json.loads(GATE_FILE.read_text())
    T = tuple(gate["target_set"])
    F = _t2_frame()
    ind, outd, dome = np.isin(F["roof"], INDOOR), np.isin(F["roof"], OUTDOOR), F["roof"] == "dome"
    tm = np.isin(F["role"], T)
    hit = tm & ind
    byk = {k: _lift(F, tm, ind, outd, k) for k in K_GRID}                   # the primary, exactly as score() builds it
    sse = {k: {s: float((((F["y"] - byk[k][0]) ** 2)[hit & (F["season"] == s)]).sum()) for s in TARGETS} for k in K_GRID}
    prim = F["mean"].copy()
    for s in TARGETS:
        before = [q for q in TARGETS if q < s]
        k = K_FIXED
        if before:
            tot = {k: sum(sse[k][q] for q in before) for k in K_GRID}
            k = max(k for k in K_GRID if tot[k] <= min(tot.values()) + 1e-9)
        prim[F["season"] == s] = byk[k][0][F["season"] == s]
    t2 = json.loads(SCORE_FILE.read_text())["results"]["indoor_mean_mult"]
    _, pooled = _paired(F, prim)
    assert abs(pooled["gain"] - t2["pooled_rows"]["gain"]) < 1e-4, (pooled, t2["pooled_rows"])   # the same primary as T2's
    sub = tm & dome
    new = np.where(sub, prim, F["mean"])
    reg = P.Registry(REG)
    if reg.entry(IDEA, LIVE_FORM) is None:
        reg.register(IDEA, LIVE_FORM, LIVE_FORM_SPEC, primary=False)
    per, pooled = _paired(F, new)
    subset = _pair(F, new, sub)
    closed = _pair(F, prim, tm & (F["roof"] == "closed"))
    v = P.verdict(per, subset=subset, sound=SOUND, registry_entry=reg.entry(IDEA, LIVE_FORM))
    bars = P.verdict(per, subset=subset, sound=SOUND)                         # what the bars alone would say; not a verdict
    _, _, base = _pick_right(F, F["median"])
    out = _rnd(json.loads(json.dumps({
        "variant": LIVE_FORM, "post_hoc": True, "adoptable": False, "spec": LIVE_FORM_SPEC, "per_season": per,
        "pooled_rows": pooled, "subset_dome_T_rows": subset, "closed_T_rows_given_up": closed, "verdict": v,
        "bars_alone_if_it_had_been_the_primary": {q: bars.get(q) for q in ("verdict", "path", "adopt", "guard")},
        "miss": {"dome_T_rows": _miss(F, new, sub), "all_rows": _miss(F, new, np.ones(len(F["y"]), bool))},
        "rows_changed": int((np.abs(new - F["mean"]) > 1e-12).sum()), "median_changed_rows": 0,
        "pick_right_changed_picks": 0, "pick_right_pairs": int(len(base))}, default=float)))
    LIVE_FORM_FILE.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(f"{LIVE_FORM}: pooled {v['pooled']['gain']:+.5f} z {v['pooled']['z']} | dome rows z {subset['z']:+.2f} n {subset['n']} | "
          f"registry verdict {v['verdict']} (adopt {v['adopt']}) | bars alone {bars['verdict']} path {bars['path']} | seasons z "
          + " ".join(f"{per[s]['z']:+.2f}" for s in TARGETS) + f" | closed rows given up z {closed['z']:+.2f} n {closed['n']}")
    print("miss", out["miss"])
    if "--record" in sys.argv:
        reg.record(IDEA, LIVE_FORM, {"summary": f"post hoc, never adoptable: pooled {v['pooled']['gain']:+.4f} sq err (z {v['pooled']['z']}), "
                                     f"dome T rows z {subset['z']}", "per_season": per, "pooled": v["pooled"], "subset": subset,
                                     "verdict": v, "bars_alone": out["bars_alone_if_it_had_been_the_primary"],
                                     "score_file": "reports/runs/indoor-mean/pm-live-form.json"})
    return out


# ---- task T3: the live layer's parameters (data/indoor_mean.json; scripts/indoor_mean.py reads them) ----
PARAMS_FILE = ROOT / "data" / "indoor_mean.json"
LIVE_ROOFS = ("dome",)          # T2: a retractable roof's "closed" is known only as played; live lifts fixed domes only
LAST_WEEK = 17                  # the fantasy season's last week: a fit through it serves the next season


def params() -> dict:
    """The registered primary's g as data for the live layer: one g for the gate's target set T, fitted on every
    graded T row in the frame (indoor = dome or closed, outdoor = outdoors or open, as scored), k = the nested pick
    for the season the fit serves (the target seasons before it; ties to the larger k), clip and row minimums as
    registered. The fit serves `for_season`: the latest graded season while it is under way (weeks after
    `through_week` only), the next one once it is complete."""
    import json
    import numpy as np
    gate = json.loads(GATE_FILE.read_text())
    if not gate.get("open"):
        raise SystemExit("gate shut: nothing to export")
    T = tuple(gate["target_set"])
    F = _t2_frame()
    ind, outd = np.isin(F["roof"], INDOOR), np.isin(F["roof"], OUTDOOR)
    tm = np.isin(F["role"], T)
    hit = tm & ind
    last_s = int(F["season"].max())
    last_w = int(F["week"][F["season"] == last_s].max())
    for_season = last_s + 1 if last_w >= LAST_WEEK else last_s
    # k: the primary's nested choice for for_season (squared error of the mean on indoor T rows, earlier seasons)
    before = [s for s in TARGETS if s < for_season]
    byk = {k: _lift(F, tm, ind, outd, k)[0] for k in K_GRID}
    tot = {k: float((((F["y"] - byk[k]) ** 2)[hit & np.isin(F["season"], before)]).sum()) for k in K_GRID}
    lo = min(tot.values())
    k = max(q for q in K_GRID if tot[q] <= lo + 1e-9) if before else K_FIXED
    y, m = F["y"], F["mean"]
    n_in, n_out = int(hit.sum()), int((tm & outd).sum())
    r_in = float(y[hit].sum() / m[hit].sum())
    r_out = float(y[tm & outd].sum() / m[tm & outd].sum())
    raw = r_in / r_out - 1.0
    g = float(np.clip(n_in / (n_in + k) * raw, -CLIP, CLIP)) if n_in >= MIN_IN and n_out >= MIN_OUT else 0.0
    pos = sorted({"RB" if r in ("lead", "other_rb") else r.upper() for r in T})
    out = {
        "note": ("The indoor mean lift's parameters (reports/research_indoor_mean.md; registry reports/registry/"
                 "indoor_mean.jsonl, primary indoor_mean_mult). Read by scripts/indoor_mean.py only while "
                 "data/indoor_mean_switch.json says JSON true. Written by `python scripts/research_indoor_mean.py "
                 "params` (offline, numpy)."),
        "g": round(g, 6), "k": int(k), "clip": CLIP, "min_in": MIN_IN, "min_out": MIN_OUT,
        "target_roles": list(T), "positions": pos, "lead_col": LEAD_COL, "lead_min": LEAD_MIN,
        "live_roofs": list(LIVE_ROOFS),
        "fit": {"season": last_s, "through_week": last_w, "for_season": for_season, "n_in": n_in, "n_out": n_out,
                "r_in": round(r_in, 6), "r_out": round(r_out, 6), "raw": round(raw, 6),
                "shrink": round(n_in / (n_in + k), 6),
                "k_sq_err_vs_k0": {str(q): round(tot[q] - tot[K_GRID[0]], 4) for q in K_GRID}},
    }
    PARAMS_FILE.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(json.dumps(out, indent=1, sort_keys=True))
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "register":
        register()
    elif cmd == "champ":
        champ_mean(sys.argv[2])
    elif cmd == "measure":
        measure()
    elif cmd == "score":
        score()
    elif cmd == "params":
        params()
    elif cmd == "pack":
        pack()
    elif cmd == "live_form":
        live_form()
    else:
        raise SystemExit("register | champ <POS> | measure | score | params | pack | live_form")
