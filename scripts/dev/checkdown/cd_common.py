"""QB check-downs research (owner, 2 Dec 2026: "Lot of check downs for new qb's right? Higher floor maybe?").
Shared loaders and point-in-time definitions (offline; numpy). Pre-registration: reports/registry/qb_checkdowns.jsonl.

Everything about an event, a role or an old-QB baseline is a function of a `Data` object and reads only games strictly
before the row's week; `Data.truncated(s, w)` drops every game at or after (s, w), so a caller can prove it
(cd_measure.self_check).

  Data            nflverse weekly player rows 2019-26 (REG): QB attempts, RB lines and team targets per team-game,
                  plus pre-2019 starts from ESPN's weekly QBR file (career starts only).
  event           the registered new-QB event for (team, season, week) and a named QB (expected or actual starter).
  roles           each RB's role from his team's earlier games this season: lead / pass / both / other.
  load_blend      the graded Blend RB matrix with the served number (blend_model.lean_weight_for / lean).
  cl_stats        mean, median, clustered SE, z, MAE, share over 0 (weights optional).
"""
from __future__ import annotations

import copy
import csv
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BAKE = ROOT / "scripts" / "dev" / "bakeoff"
for _p in (ROOT / "scripts", ROOT / "scripts" / "dev", BAKE, BAKE / "ranks", BAKE / "lines", BAKE / "audit",
           ROOT / "scripts" / "dev" / "blendfix2", HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

CACHE = ROOT / ".cache"
WORK = CACHE / "checkdown"
ROWS = WORK / "rows.json.gz"
OUT = ROOT / "reports" / "qb_checkdowns_measure.json"
# Blend matrices and walk-forward files: read-only, first folder whose files load (CD_BLEND overrides).
BLEND_DIRS = [Path(os.environ["CD_BLEND"])] if os.environ.get("CD_BLEND") else [
    ROOT / ".cache" / "blend",
    ROOT.parent / "basecheap" / ".cache" / "blend",
    ROOT.parent / "tridirect" / ".cache" / "blend"]

FIRST, LAST = 2019, 2026          # stats files read (2019 only feeds career starts)
T = tuple(range(2021, 2027))      # graded seasons
MAX_PRIOR_STARTS = 3              # the expected starter has 0-3 earlier starts for this team this season
MIN_TEAM_GAMES = 2                # the team has played 2+ games this season
VET_STARTS = 16                   # career starts before the game: < 16 first starts, >= 16 veteran
ROLE_MIN_GAMES = 2                # a back needs 2+ earlier games for the team this season to be its lead or pass back
ROLE_CELLS = ("lead-only", "pass-only", "both", "other")
EXP_CELLS = ("first starts (<16)", "veteran (16+)")


def _f(r, k):
    try:
        return float(r.get(k) or 0)
    except ValueError:
        return 0.0


class Data:
    """qb[(team, s, w)] = {gsis: pass attempts} (QBs); rb[(team, s, w)] = {gsis: line}; tgt[(team, s, w)] = team
    targets; weeks[(team, s)] = sorted played weeks; pre[gsis] = starts before 2019 (ESPN QBR file, most plays)."""

    def __init__(self, qb, rb, tgt, pre, names):
        self.qb, self.rb, self.tgt, self.pre, self.names = qb, rb, tgt, pre, names
        self.weeks = defaultdict(list)
        for (t, s, w) in tgt:
            self.weeks[(t, s)].append(w)
        for v in self.weeks.values():
            v.sort()
        self._starts = None

    @classmethod
    def load(cls):
        qb, rb, tgt, names = defaultdict(dict), defaultdict(dict), defaultdict(float), {}
        for s in range(FIRST, LAST + 1):
            with (CACHE / f"stats_player_week_{s}.csv").open(newline="") as fh:
                for r in csv.DictReader(fh):
                    if r.get("season_type", "REG") != "REG":
                        continue
                    key = (r["team"], s, int(r["week"]))
                    tgt[key] += _f(r, "targets")
                    names[r["player_id"]] = r.get("player_display_name")
                    if r["position"] == "QB":
                        qb[key][r["player_id"]] = _f(r, "attempts")
                    elif r["position"] == "RB":
                        rb[key][r["player_id"]] = {
                            "tgt": _f(r, "targets"), "car": _f(r, "carries"), "ppr": _f(r, "fantasy_points_ppr"),
                            "rec_pts": _f(r, "receptions") + 0.1 * _f(r, "receiving_yards") + 6 * _f(r, "receiving_tds")
                            + 2 * _f(r, "receiving_2pt_conversions")}
        pre, best = defaultdict(int), {}
        p = CACHE / "qbr_week_level.csv"
        if p.exists():
            with p.open(newline="") as fh:
                for r in csv.DictReader(fh):
                    if r["season_type"] != "Regular" or int(r["season"]) >= FIRST or not r.get("gsis_id"):
                        continue
                    k = (r["season"], r["game_week"], r["team_abb"])
                    if k not in best or _f(r, "qb_plays") > best[k][1]:
                        best[k] = (r["gsis_id"], _f(r, "qb_plays"))
            for g, _ in best.values():
                pre[g] += 1
        return cls(dict(qb), dict(rb), dict(tgt), dict(pre), names)

    def truncated(self, s, w):
        """The same data without any game at or after (s, w): what was known before that week's kickoffs."""
        keep = lambda k: (k[1], k[2]) < (s, w)   # noqa: E731
        return Data({k: v for k, v in self.qb.items() if keep(k)}, {k: v for k, v in self.rb.items() if keep(k)},
                    {k: v for k, v in self.tgt.items() if keep(k)}, self.pre, self.names)

    def earlier(self, team, s, w):
        """The team's played weeks this season strictly before w."""
        out = [x for x in self.weeks.get((team, s), []) if x < w]
        assert all(x < w for x in out)
        return out

    def starter(self, team, s, w):
        """Most pass attempts in a played game (own_model.History.starter_of)."""
        q = self.qb.get((team, s, w))
        if not q:
            return None
        g, a = max(q.items(), key=lambda x: (x[1], x[0]))
        return g if a > 0 else None

    def career_starts(self, g, s, w):
        """His starts on any team strictly before (s, w): 2019 on from the stats files, earlier from the QBR file."""
        if self._starts is None:
            st = defaultdict(list)
            for (t, ss, ww) in self.qb:
                q = self.starter(t, ss, ww)
                if q:
                    st[q].append((ss, ww))
            self._starts = st
        return self.pre.get(g, 0) + sum(1 for x in self._starts.get(g, ()) if x < (s, w))


def event(D: Data, team, s, w, qb):
    """The registered event for a named QB (the expected starter before kickoff, or ex post the actual one): he has
    0-3 earlier starts for this team this season, the team has played 2+ games this season, and a different QB
    started the majority of them. None otherwise. Reads only games before w."""
    if not qb:
        return None
    E = D.earlier(team, s, w)
    if len(E) < MIN_TEAM_GAMES:
        return None
    st = [D.starter(team, s, x) for x in E]
    mine = sum(1 for x in st if x == qb)
    if mine > MAX_PRIOR_STARTS:
        return None
    cnt = defaultdict(int)
    for x in st:
        if x:
            cnt[x] += 1
    if not cnt:
        return None
    old, n_old = max(cnt.items(), key=lambda x: (x[1], x[0]))
    if old == qb or 2 * n_old <= len(E):
        return None
    career = D.career_starts(qb, s, w)
    return {"qb": qb, "old": old, "start_no": mine + 1, "team_games": len(E), "old_starts": n_old,
            "old_weeks": [x for x, q in zip(E, st) if q == old], "career": career, "vet": career >= VET_STARTS}


def roles(D: Data, team, s, w):
    """{gsis: role} for the team's RBs from its earlier games this season: lead = most carries a game, pass = most
    targets a game (a game = one he played for this team; ROLE_MIN_GAMES of them). Everyone else is 'other'."""
    acc = defaultdict(lambda: [0, 0.0, 0.0])
    for x in D.earlier(team, s, w):
        assert x < w
        for g, v in D.rb.get((team, s, x), {}).items():
            a = acc[g]
            a[0] += 1; a[1] += v["car"]; a[2] += v["tgt"]
    ok = {g: a for g, a in acc.items() if a[0] >= ROLE_MIN_GAMES}
    if not ok:
        return {}
    lead = max(ok, key=lambda g: (ok[g][1] / ok[g][0], g))
    pas = max(ok, key=lambda g: (ok[g][2] / ok[g][0], g))
    if ok[lead][1] <= 0:
        lead = None
    if ok[pas][2] <= 0:
        pas = None
    out = {g: "other" for g in acc}
    if lead and lead == pas:
        out[lead] = "both"
    else:
        if lead:
            out[lead] = "lead-only"
        if pas:
            out[pas] = "pass-only"
    return out


# ----------------------------------------------------------------------------------------------- QB context
def build_ctx():
    """The point-in-time QBContext of the QB-change study (qb_change_eval.load): depth charts, injury reports and
    earlier games; never re-downloads."""
    import qb_context_eval as QE
    f = QE.readonly_fetcher()
    cfg = json.loads((ROOT / "config.json").read_text())
    league = f.sleeper(f"/league/{cfg['league_id']}")
    return QE.build_context(f, league)


def truncated_ctx(ctx, s, w):
    """The same context without any game at or after (s, w) (depth charts and reports are keyed by week and stay)."""
    c = copy.copy(ctx)
    cut = (s, w)
    c.games = {k: v for k, v in ctx.games.items() if (k[0], k[1]) < cut}
    c.team_games = defaultdict(list, {t: [x for x in v if tuple(x) < cut] for t, v in ctx.team_games.items()})
    c.qb_games = defaultdict(list, {g: [x for x in v if (x[0], x[1]) < cut] for g, v in ctx.qb_games.items()})
    c._league, c._q, c._starter = {}, {}, {}
    return c


# ----------------------------------------------------------------------------------------------- Blend rows
def load_blend():
    """(M, served, source, champ, folder): the Blend RB matrix, the served this-week number and where it came from
    ('blend' = walk-forward Blend through lean_weight_for / lean; 'own_model' = the rolling-origin champion)."""
    import blend_model as BM
    import train_blend as TB
    err = None
    for d in BLEND_DIRS:
        if not (d / "mat" / "mat_RB.npz").exists() or not (d / "wf" / "RB.json.gz").exists():
            continue
        try:
            I = TB.Inputs("RB", root=d / "mat", wf_dir=d / "wf")
            S = TB.stored_numbers(I)
        except Exception as e:  # noqa: BLE001  (a FIELDS_VERSION mismatch: try the next folder)
            err = e
            continue
        M = I.M
        raw, champ = np.asarray(S["ship"], float), np.asarray(S["champ"], float)
        leg = list(M.legacy)
        names = tuple(BM.QB_LEAN_COLS) + (BM.RET_LEAN_COL,)
        cols = {c: (M.X[:, M.ci[c]].astype(float) if c in M.ci else M.L[:, leg.index(c)].astype(float) if c in leg
                    else None) for c in names}
        imp = M.L[:, leg.index("implied")]
        out = champ.copy()
        src = np.array(["own_model"] * M.n, dtype=object)
        for i in range(M.n):
            if np.isnan(raw[i]) or np.isnan(champ[i]):
                continue
            r = {c: (None if np.isnan(v[i]) else float(v[i])) for c, v in cols.items() if v is not None}
            wt = BM.lean_weight_for(None if np.isnan(imp[i]) else float(imp[i]), "RB", r)
            out[i] = BM.lean(float(raw[i]), None, float(champ[i]), None, wt)[0]
            src[i] = "blend"
        return M, out, src, champ, d
    raise SystemExit(f"no loadable Blend RB matrix in {BLEND_DIRS}: {err}")


# ----------------------------------------------------------------------------------------------- statistics
def cl_stats(x, cl, wt=None):
    """Mean of x with its SE clustered on cl (weights optional), plus median, MAE and the share above 0."""
    x = np.asarray(x, float)
    n = len(x)
    if n == 0:
        return {"n": 0}
    wt = np.ones(n) if wt is None else np.asarray(wt, float)
    W = wt.sum()
    mu = float((wt * x).sum() / W)
    acc = defaultdict(float)
    for c, v, a in zip(cl, x, wt):
        acc[c] += a * (v - mu)
    s = np.array(list(acc.values()))
    G = len(s)
    se = float(np.sqrt(G / (G - 1) * np.sum(s ** 2)) / W) if G > 1 else None
    order = np.argsort(x)
    cw = np.cumsum(wt[order]) / W
    med = float(x[order][min(np.searchsorted(cw, 0.5), n - 1)]) if wt is not None and not np.all(wt == 1) \
        else float(np.median(x))
    return {"n": int(n), "clusters": int(G), "mean": mu, "median": med, "se": se,
            "z": (mu / se if se else None), "mae": float((wt * np.abs(x)).sum() / W),
            "share_over": float((wt * (x > 0)).sum() / W)}


def diff_stats(a, b):
    """a minus b for two cl_stats blocks from separate clusters (treated minus control)."""
    if not a.get("n") or not b.get("n") or not a.get("se") or not b.get("se"):
        return {"n": a.get("n", 0)}
    se = float(np.hypot(a["se"], b["se"]))
    d = a["mean"] - b["mean"]
    return {"diff": d, "se": se, "z": d / se if se else None}
