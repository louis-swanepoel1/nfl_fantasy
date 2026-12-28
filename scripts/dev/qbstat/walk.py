"""QB stat-line constants derived: the walk harness (job 4b; reports/derivation_protocol.md; registry
reports/registry/qb_statline_20261228.jsonl). Research only: reads .cache, writes only under QBSTAT_OUT
(default .cache/qbstat) and, through protocol.Registry, the registry. Not read by any build. numpy, offline.

    python scripts/dev/qbstat/walk.py remake six  '{}' '{"qb_proj.K_ATT": 150}' ...   # 2020-26 rows (Universe on .cache)
    python scripts/dev/qbstat/walk.py remake wide '{}' ...                            # 2012-20 rows (work_F2012)
    python scripts/dev/qbstat/walk.py control                                        # reproduction + exact-0 check

A constant is changed by setting the module attribute in this process and rebuilding the projector; no module is
edited. See README.md here for the functions (remake, served, score, nested, verdict)."""
from __future__ import annotations

import gzip
import json
import os
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(1, str(ROOT / "scripts" / "dev" / "seasonwt"))
OUT = Path(os.environ.get("QBSTAT_OUT", ROOT / ".cache" / "qbstat"))
REG = ROOT / "reports" / "registry" / "qb_statline_20261228.jsonl"
WINDOWS = {"six": (ROOT / ".cache", 2020, 2026), "wide": (ROOT / ".cache" / "seasonwt" / "work_F2012", 2012, 2020)}
SEED, BOOT = 20261228, 1000
MOVE = 0.05          # targeted rows: the served number moves by this much or more (registered)
THIN = 300
TODAY = {"qb_proj.K_ATT": 300, "qb_proj.K_GAMES": 6, "qb_proj.K_DEF": 400, "qb_proj.DEF_EXP": 0.5,
         "qb_proj.TD_IMPLIED_EXP": 1.0, "qb_proj.PRIOR_DB": 60, "qb_proj.SEASON_WEIGHT": 0.5,
         "qb_proj.CAL_SEASONS": 3, "qb_proj.QB_GAMES": 16, "qb_rush.K_RUN_GAMES": 4, "qb_rush.K_SCR_DB": 150,
         "qb_rush.K_YPC": 20, "qb_rush.K_GL_SHARE": 6, "qb_rush.K_TEAM_GL": 6, "qb_rush.K_40": 60}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def tag(over: dict) -> str:
    """File tag of an override: 'today' or 'qb_proj.K_ATT=150[,..]' (sorted; values %g)."""
    over = {k: v for k, v in over.items() if TODAY.get(k) != v}
    return ",".join(f"{k}={v:g}" for k, v in sorted(over.items())) or "today"


def own_path(window: str, over: dict) -> Path:
    return OUT / f"own_{window}_{tag(over)}.json"


_IDS: dict = {}


def gsis_of(r: dict):
    """His gsis id: the row's, else through own_model_eval.sleeper_to_gsis (the 2020-25 packs carry sleeper ids)."""
    if r.get("gsis"):
        return r["gsis"]
    if not _IDS:
        import own_model_eval as E
        _IDS.update(E.sleeper_to_gsis())
        _IDS[""] = None
    return _IDS.get(r.get("sleeper_id") or "")


def key(r: dict) -> str:
    return f"{r['season']}|{r['week']}|{gsis_of(r)}|{r['team']}"


# ---------------------------------------------------------------------------
# (i) remake: qb_own re-made point-in-time under an override, one Universe per window
# ---------------------------------------------------------------------------
def apply(over: dict):
    """Set the module attributes of an override ({'qb_proj.K_ATT': 150}); SEASON_WEIGHT d -> (1, d, d*d). Returns
    the saved values for restore()."""
    import importlib
    saved = {}
    for k, v in over.items():
        mod, name = k.split(".")
        m = importlib.import_module(mod)
        saved[k] = getattr(m, name)
        setattr(m, name, (1.0, float(v), float(v) ** 2) if name == "SEASON_WEIGHT" else v)
    return saved


def restore(saved: dict):
    import importlib
    for k, v in saved.items():
        mod, name = k.split(".")
        setattr(importlib.import_module(mod), name, v)


def window_qb_rows(window: str) -> list[dict]:
    """The stored QB rows a window's Universe covers. six: own_model_eval.augmented_rows (the 2020-25 packs and
    this season); wide: .cache/longhist/rows_2012..2020."""
    import own_model_eval as E
    rows = E.augmented_rows(log=lambda *a: None) if window == "six" else E.wide_rows()
    rows = [r for r in rows if r["pos"] == "QB"]
    for r in rows:
        gsis_of(r)                                # fill the id map before a Builder repoints the cache
    return rows


class Remaker:
    """One Universe (BR.Builder: matrix.Universe on first..upto, as the stored rows were built) and its stored QB
    rows. make(over) -> {key: qb_own} for every QB row with a gsis, by the route that reproduces the stored value
    under today's constants: 'proj' (qb_proj.qb_value pts), 'full' (as_starter: matrix's hurt-starter rewrite),
    'kept' (the stored value: the last-4 fallback or a value neither route gives; counted)."""

    def __init__(self, window: str):
        import build_rows as BR
        W, first, upto = WINDOWS[window]
        self.window = window
        self.rows = window_qb_rows(window)        # before Builder repoints own_model_eval.CACHE
        self.U = BR.Builder(W, first, upto).U
        self.kind = None

    def _project(self):
        import qb_proj
        pj = qb_proj.build(self.U)
        out = {}
        for r in self.rows:
            g = gsis_of(r)
            if not g:
                continue
            a = b = None
            try:
                v = pj.project(g, r["team"], r["season"], r["week"])
                a = v.get("pts") if v else None
                v = pj.project(g, r["team"], r["season"], r["week"], as_starter=True)
                b = v.get("pts") if v else None
            except Exception:  # noqa: BLE001  (matrix.qb_factors' fallback)
                pass
            out[key(r)] = (a, b)
        return out

    def classify(self) -> dict:
        got = self._project()
        self.kind, self.resid = {}, []
        for r in self.rows:
            k = key(r)
            if k not in got or r.get("qb_own") is None:
                continue
            a, b = got[k]
            s = float(r["qb_own"])
            if a is not None and abs(a - s) <= 0.006:
                self.kind[k] = "proj"
            elif b is not None and abs(b - s) <= 0.006:
                self.kind[k] = "full"
            else:
                self.kind[k] = "kept"
                self.resid.append((k, s, a, b, r.get("recent")))
        return dict(Counter(self.kind.values()))

    def make(self, over: dict) -> dict:
        if self.kind is None:
            self.classify()
        saved = apply(over)
        try:
            got = self._project()
        finally:
            restore(saved)
        out = {}
        for r in self.rows:
            k = key(r)
            kd = self.kind.get(k)
            if kd in ("proj", "full"):
                v = got[k][0 if kd == "proj" else 1]
                out[k] = v if v is not None else r["qb_own"]
        return out


def make_cells(window: str) -> None:
    """cells_<window>.json: {key: [new starter, QB change]} for the registered cells, from qb_context on the window's
    Universe. new starter: he is the expected starter and has under 8 career starts (most dropbacks of his team's
    game, 10+) before the week; the 2020-26 Universe adds his 2012-19 starts from starts_wide.json (run wide first),
    so only starts before 2012 are unseen. QB change: the expected starter is not the man who started the team's
    last game (qb_context.team_history / game_starter)."""
    import qb_context
    R = Remaker(window)
    ctx = qb_context.context_for(R.U)
    first = WINDOWS[window][1]
    games = sorted((k for k in ctx.games if k[0] >= first), key=lambda k: (k[0], k[1]))
    starts = defaultdict(list)                # gsis -> [(s, w)] he started
    for (gs, gw, t) in games:
        q = ctx.game_starter(gs, gw, t)
        if q and ctx.games[(gs, gw, t)][q]["db"] >= 10:
            starts[q].append((gs, gw))
    OUT.mkdir(parents=True, exist_ok=True)
    early = {}
    if window == "wide":
        (OUT / "starts_wide.json").write_text(json.dumps({q: sum(1 for x in v if x[0] <= 2019) for q, v in starts.items()}))
    else:
        early = json.loads((OUT / "starts_wide.json").read_text())
    out = {}
    for r in R.rows:
        g, t, s_, w_ = gsis_of(r), r["team"], r["season"], r["week"]
        if not g:
            continue
        exp = ctx.expected_starter(t, s_, w_)[0]
        n = early.get(g, 0) + sum(1 for x in starts.get(g, ()) if x < (s_, w_))
        hist = ctx.team_history(t, s_, w_, 1)
        last = ctx.game_starter(hist[0][0], hist[0][1], t) if hist else None
        out[key(r)] = [bool(exp == g and n < 8), bool(exp == g and last is not None and last != g)]
    (OUT / f"cells_{window}.json").write_text(json.dumps(out))
    log(window, "cells", len(out), "new", sum(v[0] for v in out.values()), "change", sum(v[1] for v in out.values()))


def remake(overs: list[dict], window: str, force: bool = False) -> None:
    """Write own_<window>_<tag>.json for every override not on disk (the cache is the file)."""
    OUT.mkdir(parents=True, exist_ok=True)
    todo = [o for o in overs if force or not own_path(window, o).exists()]
    if not todo:
        return
    R = Remaker(window)
    t = time.time()
    kinds = R.classify()
    log(window, "rows", len(R.rows), "routes", kinds, f"({time.time() - t:.0f}s)")
    (OUT / f"kinds_{window}.json").write_text(json.dumps({"kinds": kinds, "kept_sample": R.resid[:60],
                                                           "n_rows": len(R.rows)}))
    for o in todo:
        t = time.time()
        own_path(window, o).write_text(json.dumps(R.make(o)))
        log(window, tag(o), f"{time.time() - t:.0f}s")


def load_own(over: dict) -> dict:
    """{window: {key: qb_own}} of an override (both windows must be on disk)."""
    return {w: json.loads(own_path(w, over).read_text()) for w in WINDOWS}


# ---------------------------------------------------------------------------
# (ii) served: rolling-origin own_model Base QB predictions on rows carrying an arm's qb_own
# ---------------------------------------------------------------------------
class Frame:
    """The wide window's QB rows (today's 2020-26 rows first, then the 2012-20 wide rows: own_model_eval.window_rows'
    order restricted to QB) and the walk on them. Fits are QB-only (own_model fits one model a position), so a
    QB-only Data gives the full harness's QB predictions (checked by `control`)."""

    def __init__(self):
        import calibrate as C
        import history_window as HW
        import own_model as OM
        import own_model_eval as E
        self.C, self.E, self.OM = C, E, OM
        self.win = HW.Window("wide")
        self.rows = [r for r in E.window_rows(self.win, log=lambda *a: None) if r["pos"] == "QB"]
        self.opp = C.opponents()
        self._wide_opp()
        self.D0, self.cols0 = self._data(self.rows)
        self.seasons = [s for s in self.win.seasons_for("QB")]
        self.scored = self.D0.graded & E.scored_rows(self.D0, self.win) & self.D0.__dict__["season"].__ge__(self.seasons[0])
        self.base = None

    def _wide_opp(self):
        import csv
        f = WINDOWS["wide"][0] / "games.csv"
        with f.open(newline="") as fh:
            for g in csv.DictReader(fh):
                if g["game_type"] == "REG":
                    s, w = int(g["season"]), int(g["week"])
                    self.opp.setdefault((s, w, g["home_team"]), g["away_team"])
                    self.opp.setdefault((s, w, g["away_team"]), g["home_team"])

    def _data(self, rows):
        import numpy as np
        D = self.C.Data(rows, self.opp)
        D.is_wide = np.array([bool(r.get("_wide")) for r in rows])
        return D, self.E.Cols(D)

    def arm_rows(self, own: dict) -> list[dict]:
        """The rows with qb_own replaced from load_own()'s maps (a row without a re-made value keeps its own)."""
        out = []
        for r in self.rows:
            v = own["wide" if r.get("_wide") else "six"].get(key(r))
            out.append(r if v is None or v == r.get("qb_own") else {**r, "qb_own": v})
        return out

    def served(self, rows=None, refit_rows=None):
        """Rolling-origin Base QB predictions (own_model_eval.walk_window, wide; NaN off graded rows). rows: an arm's
        rows (arm_rows); None: the stored rows. refit_rows: diagnostic predict_only is served(arm) fitted on today's
        rows: not supported by walk_window, done in predict_only()."""
        D, cols = (self.D0, self.cols0) if rows is None else self._data(rows)
        return self.E.walk_window(D, cols, lambda p: self.OM.FEATURES[p], self.win, positions=("QB",))

    def predict_only(self, rows):
        """Diagnostic: every fit on today's rows, the prediction on the arm's rows."""
        import numpy as np
        E, D0, c0 = self.E, self.D0, self.cols0
        D1, c1 = self._data(rows)
        out = np.full(D0.n, np.nan)
        first = E.window_first_scored()
        names = self.OM.FEATURES["QB"]
        r = self.OM.ridge("QB")
        for s in self.seasons:
            early = s < first
            src = D0.is_wide if early else ~D0.is_wide
            for w in self.C.proto_weeks(s):
                test = D0.graded & src & (D0.season == s) & (D0.week == w)
                if not test.any():
                    continue
                train = src & ((D0.season < s) | ((D0.season == s) & (D0.week < w)))
                if early:
                    f = self.win.fit_from("QB")
                    with E.lifted_cut():
                        pair = E.fit_gated(D0, c0, train & (D0.season >= f), "QB", s, names, r, True, {"ramp_first": f})
                        out[test] = E.predict_gated(D1, c1, pair, test, "QB", names)
                else:
                    pair = E.fit_gated(D0, c0, train, "QB", s, names, r, True, None)
                    out[test] = E.predict_gated(D1, c1, pair, test, "QB", names)
        return out


# ---------------------------------------------------------------------------
# (iii) score: miss size, pick-right on close pairs, cells, targeted rows
# ---------------------------------------------------------------------------
def paired(err_a, err_b, cluster) -> dict:
    """Paired MAE comparison, gain + = b better; SE clustered by team-game (calibrate.compare's method)."""
    import numpy as np
    d = err_a - err_b
    n = len(d)
    if not n:
        return {"n": 0}
    _, inv = np.unique(cluster, return_inverse=True)
    sums = np.bincount(inv, weights=d)
    g = len(sums)
    se = float(np.sqrt(g / max(g - 1, 1) * np.sum((sums - d.sum() / g) ** 2)) / n) if g > 1 else 0.0
    gain = float(d.mean())
    mae_a = float(err_a.mean())
    return {"gain": gain, "se": se, "z": (gain / se if se > 0 else None), "n": int(n), "mae_a": mae_a,
            "mae_b": float(err_b.mean()), "pct": gain / mae_a if mae_a else None}


def by_season(F: Frame, a, b, mask) -> dict:
    import numpy as np
    D = F.D0
    ea, eb = np.abs(a - D.actual), np.abs(b - D.actual)
    out = {}
    for s in F.seasons:
        m = mask & (D.season == s) & ~np.isnan(a) & ~np.isnan(b)
        if m.any():
            out[s] = paired(ea[m], eb[m], D.cluster[m])
    return out


def pick_right(F: Frame, a, b, mask, close=None) -> dict:
    """pairwise.hit_rate on close pairs, group (season, week, position): today (a) against the arm (b); the
    difference b - a with a bootstrap SE over season-weeks (BOOT resamples, seed SEED)."""
    import numpy as np
    import pairwise as PW
    close = PW.CLOSE if close is None else close
    D = F.D0
    m = mask & ~np.isnan(a) & ~np.isnan(b)
    groups = defaultdict(list)
    for i in np.where(m)[0]:
        groups[(int(D.season[i]), int(D.week[i]))].append(i)
    gk = sorted(groups)
    cnt = np.zeros((len(gk), 4))          # close pairs and hits, a then b
    for j, g in enumerate(gk):
        ix = groups[g]
        for arm, v in ((0, a), (1, b)):
            h = PW.hit_rate([((g, "QB"), float(v[i]), float(D.actual[i])) for i in ix], close=close)
            cnt[j, 2 * arm] = h["close_pairs"]
            cnt[j, 2 * arm + 1] = (h["close_hit"] or 0.0) * h["close_pairs"]
    def rates(c):
        t = c.sum(axis=0)
        ra, rb = (t[1] / t[0] if t[0] else np.nan), (t[3] / t[2] if t[2] else np.nan)
        return ra, rb
    ra, rb = rates(cnt)
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(gk), size=(BOOT, len(gk)))
    t = cnt[idx].sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        dd = t[:, 3] / t[:, 2] - t[:, 1] / t[:, 0]
    se = float(np.nanstd(dd, ddof=1)) if len(gk) > 1 else 0.0
    diff = float(rb - ra)
    return {"today": float(ra), "arm": float(rb), "diff": diff, "se": se, "z": (diff / se if se > 0 else None),
            "close_pairs_today": int(cnt[:, 0].sum()), "close_pairs_arm": int(cnt[:, 2].sum()), "close": close}


def cell_masks(F: Frame, base) -> dict:
    """The registered cells: new starters and QB-change weeks (make_cells' files; a Frame look-alike without them
    has neither), week bands, top 12 QBs of the week on today's number against the rest."""
    import numpy as np
    D = F.D0
    new, chg = np.zeros(D.n, bool), np.zeros(D.n, bool)
    if all((OUT / f"cells_{w}.json").exists() for w in WINDOWS) and D.rows and "pos" in D.rows[0]:
        c = {w: json.loads((OUT / f"cells_{w}.json").read_text()) for w in WINDOWS}
        for i, r in enumerate(D.rows):
            v = c["wide" if r.get("_wide") else "six"].get(key(r))
            if v:
                new[i], chg[i] = v
    top = np.zeros(D.n, bool)
    g = defaultdict(list)
    for i in np.where(~np.isnan(base))[0]:
        g[(D.season[i], D.week[i])].append(i)
    for ix in g.values():
        for i in sorted(ix, key=lambda i: -base[i])[:12]:
            top[i] = True
    return {"new_starter": new, "qb_change": chg, "weeks_1_6": D.week <= 6,
            "weeks_7_12": (D.week >= 7) & (D.week <= 12), "weeks_13_17": D.week >= 13, "top12": top, "rest": ~top}


def score(F: Frame, a, b, cells: bool = True, close1: bool = False) -> dict:
    """today's served numbers a against an arm's b: per season and pooled (equal season weight, protocol.pooled),
    targeted rows (served number moves MOVE+), close-pair pick-right, the cells."""
    import numpy as np
    import protocol as P
    D = F.D0
    use = F.scored & ~np.isnan(a) & ~np.isnan(b)
    per = by_season(F, a, b, use)
    moved = use & (np.abs(a - b) >= MOVE)
    tper = by_season(F, a, b, moved)
    out = {"seasons": per, "pooled": P.pooled(per), "n": int(use.sum()),
           "targeted": {"n": int(moved.sum()), "pooled": P.pooled(tper) if tper else {"n": 0},
                        "all_rows": paired(np.abs(a - D.actual)[moved], np.abs(b - D.actual)[moved], D.cluster[moved])},
           "pick_right": pick_right(F, a, b, use),
           "pick_right_seasons": {s: pick_right(F, a, b, use & (D.season == s)) for s in F.seasons if s >= 2021}}
    six = {s: d for s, d in per.items() if s >= 2021}
    out["six_season_only"] = {"pooled": P.pooled(six), "pick_right": pick_right(F, a, b, use & (D.season >= 2021))}
    if close1:
        out["pick_right_close1"] = pick_right(F, a, b, use, close=1.0)
    if cells:
        out["cells"] = {}
        for name, m in cell_masks(F, a).items():
            if name.startswith("_"):
                continue
            cp = by_season(F, a, b, use & m)
            n = int((use & m).sum())
            out["cells"][name] = {"n": n, "thin": n < THIN, "pooled": P.pooled(cp) if cp else {"n": 0}}
    return out


def raw_own(F: Frame, own: dict) -> dict:
    """Diagnostic raw_qb_own: MAE of the raw qb_own (no refit), the arm against the stored value, scored rows."""
    import numpy as np
    import protocol as P
    D = F.D0
    a = np.array([np.nan if r.get("qb_own") is None else float(r["qb_own"]) for r in D.rows])
    b = np.array([np.nan if r.get("qb_own") is None else float(r["qb_own"]) for r in F.arm_rows(own)])
    per = by_season(F, a, b, F.scored)
    return {"seasons": per, "pooled": P.pooled(per)}


# ---------------------------------------------------------------------------
# (iv) nested: per-season picks, the 2027 pick, pooled optimum + interval, plateau centre
# ---------------------------------------------------------------------------
def nested(F: Frame, grid: list, preds: dict, today) -> dict:
    """grid: the values; preds: {value: served predictions} (today's included); objective = served MAE, seasons at
    equal weight. Season Y reads the value with the lowest mean of per-season MAEs over the scored seasons before Y
    (the first reads today's; ties: nearest today's, then the lower). Returns the picks, the nested prediction
    vector, the 2027 pick (all scored seasons), the pooled optimum with a team-game bootstrap interval (BOOT
    resamples of team-games within season, seed SEED) and the plateau centre (median grid value within 1 SE of
    the best; SE = the paired clustered SE of best against that value)."""
    import numpy as np
    D = F.D0
    grid = sorted(grid)
    use = F.scored.copy()
    for v in grid:
        use &= ~np.isnan(preds[v])
    err = {v: np.abs(preds[v] - D.actual) for v in grid}
    mae = {v: {s: float(err[v][use & (D.season == s)].mean()) for s in F.seasons if (use & (D.season == s)).any()}
           for v in grid}
    seas = sorted(mae[grid[0]])

    def best(ss):
        if not ss:
            return today
        sc = {v: float(np.mean([mae[v][s] for s in ss])) for v in grid}
        lo = min(sc.values())
        tied = [v for v in grid if sc[v] <= lo + 1e-12]
        return sorted(tied, key=lambda v: (abs(v - today), v))[0]
    picks = {s: best([x for x in seas if x < s]) for s in seas}
    pred = np.full(D.n, np.nan)
    for s in seas:
        m = D.season == s
        pred[m] = preds[picks[s]][m]
    pooled = {v: float(np.mean([mae[v][s] for s in seas])) for v in grid}
    opt = best(seas)
    # bootstrap of the pooled optimum: team-games resampled within season
    rng = np.random.default_rng(SEED)
    per_cluster = {}
    for s in seas:
        m = np.where(use & (D.season == s))[0]
        cl, inv = np.unique(D.cluster[m], return_inverse=True)
        E = np.stack([np.bincount(inv, weights=err[v][m], minlength=len(cl)) for v in grid])   # grid x clusters
        cnt = np.bincount(inv, minlength=len(cl)).astype(float)
        per_cluster[s] = (E, cnt)
    draws = []
    for _ in range(BOOT):
        tot = np.zeros(len(grid))
        for s in seas:
            E, cnt = per_cluster[s]
            ix = rng.integers(0, len(cnt), len(cnt))
            tot += E[:, ix].sum(axis=1) / cnt[ix].sum()
        j = int(np.argmin(tot))
        draws.append(grid[j])
    draws = np.array(draws, float)
    plateau = []
    for v in grid:
        d = {s: paired(err[v][use & (D.season == s)], err[opt][use & (D.season == s)], D.cluster[use & (D.season == s)])
             for s in seas}
        import protocol as P
        p = P.pooled(d)
        if v == opt or p["gain"] <= (p.get("se") or 0.0):
            plateau.append(v)
    return {"grid": grid, "picks": picks, "pick_2027": opt, "pred": pred, "pooled_mae": pooled,
            "pooled_opt": opt, "opt_interval": [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))],
            "opt_boot_share_today": float((draws == today).mean()),
            "plateau": plateau, "plateau_centre": float(np.median(plateau)),
            "edge": opt in (grid[0], grid[-1]), "season_mae": mae}


# ---------------------------------------------------------------------------
# (v) verdict
# ---------------------------------------------------------------------------
def verdict(sc: dict, sound: str, entry=None) -> dict:
    """protocol.verdict on the sound path with the season check (2021-26 each a season; pre-2021 pooled only), plus
    the registered pick-right bar (close-pair z >= -1)."""
    import protocol as P
    seasons = tuple(sorted(sc["seasons"]))
    kw = {} if entry is None else {"registry_entry": entry}
    v = P.verdict(sc["seasons"], subset=sc["targeted"]["all_rows"] if sc["targeted"]["n"] else None, sound=sound,
                  seasons=seasons, pooled_only=P.pooled_only_seasons(seasons), **kw)
    pz = sc["pick_right"]["z"]
    ok_pick = pz is None or pz >= -1
    return {"adopt": bool(v["adopt"]) and ok_pick, "path": v.get("path"), "verdict": v.get("verdict"),
            "guard": v.get("guard"), "season_block": v.get("season_block"), "reasons": v.get("reasons"),
            "pick_right_ok": ok_pick, "pooled": v.get("pooled"), "subset": v.get("subset")}


def control():
    """Acceptance: today's constants through remake() reproduce the stored qb_own, and score exactly 0."""
    import numpy as np
    F = Frame()
    own = load_own({})
    res = {}
    for w in WINDOWS:
        k = json.loads((OUT / f"kinds_{w}.json").read_text())
        res[w] = k["kinds"]
    rows = F.arm_rows(own)
    diff = [abs(float(a["qb_own"]) - float(b["qb_own"])) for a, b in zip(F.rows, rows) if a.get("qb_own") is not None]
    rng = np.random.default_rng(SEED)
    samp = rng.choice(len(diff), 200, replace=False)
    a = F.served()
    b = F.served(rows)
    sc = score(F, a, b, cells=False)
    out = {"routes": res, "rows": len(F.rows), "scored": int(F.scored.sum()), "seasons": F.seasons,
           "sample200_max_abs_diff": float(max(diff[i] for i in samp)), "all_max_abs_diff": float(max(diff)),
           "control_gain": sc["pooled"]["gain"], "control_max_pred_diff": float(np.nanmax(np.abs(a - b))),
           "mae_today": {s: d["mae_a"] for s, d in sc["seasons"].items()}, "n_by_season": {s: d["n"] for s, d in sc["seasons"].items()}}
    (OUT / "control.json").write_text(json.dumps(out, indent=1))
    np.save(OUT / "served_today.npy", a)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "remake":
        remake([json.loads(x) for x in sys.argv[3:]], sys.argv[2])
    elif sys.argv[1] == "cells":
        make_cells(sys.argv[2])
    elif sys.argv[1] == "control":
        control()
