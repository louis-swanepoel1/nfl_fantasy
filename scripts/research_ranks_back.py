"""Expert ranks back? Measure restoring each removed use against today's main (offline research; numpy).

Owner, 7 Dec 2026: "Include it then. Everywhere it helps. Like they were wrong on wr's, we can adjust for a specific
season and reduce their weight slightly." This reverses the 5 Dec removal (reports/remove_expert_ranks.md). Phase 1
measures only; nothing here is wired. Variants were registered before scoring: scripts/dev/ranksback/registry.json.

    python3 scripts/research_ranks_back.py rows      # Base rows + dated rank fields  -> .cache/ranksback/rows.npz
    python3 scripts/research_ranks_back.py base      # Base (own_model) walks, control and rank variants
    python3 scripts/research_ranks_back.py blend     # served blend recipes: Base flows, WR member variants, R3x
    python3 scripts/research_ranks_back.py source    # 2025-26 fade: scrape cadence, age and raw signal by season
    python3 scripts/research_ranks_back.py tags      # buy-low / sell-high against the served number
    python3 scripts/research_ranks_back.py all
    ... [--rb-export PATH]                           # the RB stack's export `served` reads (default: checked out)

Inputs: the Base rows (own_model_eval.augmented_rows, FIELDS_VERSION 14, league points), the blend's walk-forward
series and labels from the `blend-train` branch (wf/<pos>.json.gz, fstore/lb_<s>.jsonl.gz; set BLEND_TRAIN to a
folder holding them), the rank history (data/training/ecr_hist.json.gz) plus the ledger's recorded scrapes
(LEDGER_DIR), read point-in-time by ecr_hist.ECR.features: the latest scrape dated strictly before the game's date,
within MAX_AGE, keyed by gsis id as the blend's training rows (dev/bakeoff/ranks/feats.source).

Scoring: rolling origin 2021-26, identical rows, d = |base miss| - |variant miss| (+ = variant better), SE clustered
by team-game, seasons pooled with equal weights (protocol.pooled's rule); the control scores exactly 0.
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "dev" / "bakeoff"))
# The RB stack's export that `served` reads its weights from: the checked-out file unless a run names another
# (`--rb-export PATH`, or the `export_path` argument). After a refit the checked-out file is the refit export, so
# "today's weights" needs the pre-refit one, e.g. `git show 012623d:data/models/blend_RB/export.json`.
RB_EXPORT = ROOT / "data" / "models" / "blend_RB" / "export.json"
sys.path.insert(0, str(HERE / "dev" / "bakeoff" / "ranks"))

OUT = ROOT / ".cache" / "ranksback"
BT = Path(os.environ.get("BLEND_TRAIN") or OUT / "bt")
TARGETS = (2021, 2022, 2023, 2024, 2025, 2026)
SKILL = ("RB", "WR", "TE")
WK = ["ecr_wk_l", "ecr_wk_l2", "ecr_wk_inv", "ecr_wk_na"]
ROS = ["ecr_ros_l", "ecr_ros_l2", "ecr_ros_inv", "ecr_ros_na"]
PRE = ["ecr_pre_l", "ecr_pre_na", "ecr_pre_fade"]
ALL_RK = WK + ROS + PRE + ["om_rb_esh"]
KEEP = ["om_lead", "om_g", "om_back", "om_newteam", "om_mate_out", "om_newqb", "om_qchg", "qb_good_delta",
        "implied", "nw_r_inj", "om_rookie"]
# The Base variants (registry A): rank inputs added to own_model.FEATURES, exactly the pre-5-Dec set at "A_all".
BASE_VARIANTS = {
    "A_wk": {"RB": WK + ["om_rb_esh"], "WR": WK, "TE": WK},
    "A_wk_ros": {"RB": WK + ROS + ["om_rb_esh"], "WR": WK + ROS, "TE": WK + ROS},
    "A_all": {"RB": WK + ROS + PRE + ["om_rb_esh"], "WR": WK + ROS + PRE, "TE": WK},
    # after the first results (not in the registry): RB without the backfield share, to price om_rb_esh alone
    "A_all_noesh": {"RB": WK + ROS + PRE},
}
STARTERS = {"RB": 12, "WR": 24, "TE": 12}
SHIFT_MIN_ROWS = 300   # dev/bakeoff/champcheck.SHIFT_MIN_ROWS


def log(*a):
    print(*a, flush=True)


# ------------------------------------------------------------------------------------------------ rows
def gamedays():
    """(season, week, team) -> (gameday, game_id), and team -> sorted [(gameday)] of its regular-season games."""
    by, team_days = {}, defaultdict(list)
    with (ROOT / ".cache" / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            if g.get("game_type") not in ("REG", None):
                continue
            s, w = int(g["season"]), int(g["week"])
            for t in (g["home_team"], g["away_team"]):
                by[(s, w, t)] = (g["gameday"], g["game_id"])
                if g.get("home_score") not in ("", "NA", None):
                    team_days[t].append(g["gameday"])
    return by, {t: sorted(v) for t, v in team_days.items()}


def ledger_dir():
    d = os.environ.get("LEDGER_DIR")
    return Path(d) if d else (OUT / "ledger" if (OUT / "ledger").exists() else None)


def build_rows():
    """Base rows of RB/WR/TE (2020-26) with the removed rank fields (gsis-keyed, point-in-time) and om_rb_esh."""
    import calibrate as C
    import own_model_eval as E
    import feats as Fe
    sys.path.insert(0, str(HERE / "fsg"))
    import champ as CH
    t = time.time()
    rows = E.augmented_rows(log)
    CH.Champion().keyed(rows)
    src = Fe.source(ledger_dir=ledger_dir())
    log("rank sources:", src.sources[:2], "...", src.sources[-3:])
    gd, team_days = gamedays()
    for r in rows:
        if r["pos"] not in SKILL:
            continue
        day, gid = gd.get((r["season"], r["week"], r.get("team")), (None, None))
        r["_day"], r["_gid"] = day, gid
        f = Fe.row_features(src, str(r.get("pid")), r["pos"], r["season"], day, r.get("om_g") or 0.0) \
            if day else dict.fromkeys(WK + ROS + PRE)
        for k in WK + ROS + PRE:
            r[k] = f.get(k)
        sc = src.scrape("wk", r["pos"], Fe.before_date(day)) if day else None
        r["_scrape"] = sc
        prev = [d for d in team_days.get(r.get("team"), []) if day and d < day]
        r["_prev"] = prev[-1] if prev else None
    rb = [r for r in rows if r["pos"] == "RB"]
    Fe.backfield(rb, lambda r: (r["season"], r["week"], r.get("team")))
    D = C.Data(rows, C.opponents())
    OUT.mkdir(parents=True, exist_ok=True)
    import pickle
    with (OUT / "rows.pkl").open("wb") as fh:
        pickle.dump(rows, fh, protocol=4)
    log(f"rows: {len(rows)} ({time.time() - t:.0f}s)")
    return rows, D


def build_stale():
    """The midweek state (dev/bakeoff/rankgate): each row's rank fields as a build before the week's Friday scrape
    reads them, i.e. a scrape dated at least 3 days before the game (normally last week's). {key: fields}."""
    import feats as Fe
    import pickle
    rows, _ = load_rows()
    src = Fe.source(ledger_dir=ledger_dir())
    out = {}
    rb = []
    for r in rows:
        if r["pos"] not in SKILL or not r.get("_day"):
            continue
        f = Fe.row_features(src, str(r.get("pid")), r["pos"], r["season"], r["_day"], r.get("om_g") or 0.0, 3)
        d = {k: f.get(k) for k in WK + ROS + PRE}
        d["_k"] = (r["season"], r["week"], r.get("team"))
        out[f"{r['season']}|{r['week']}|{r.get('pid')}"] = d
        if r["pos"] == "RB":
            rb.append(d)
    Fe.backfield(rb, lambda d: d["_k"])
    with (OUT / "stale.pkl").open("wb") as fh:
        pickle.dump(out, fh, protocol=4)
    return out


def load_stale():
    import pickle
    with (OUT / "stale.pkl").open("rb") as fh:
        return pickle.load(fh)


def load_rows():
    import pickle
    import calibrate as C
    with (OUT / "rows.pkl").open("rb") as fh:
        rows = pickle.load(fh)
    return rows, C.Data(rows, C.opponents())


# ------------------------------------------------------------------------------------------------ Base walks
class StaleCols:
    """own_model_eval.Cols reading the midweek-state rank fields (build_stale) in place of the final ones."""

    def __init__(self, cols, rows, stale):
        self.base, self.cache = cols, {}
        self.rows = rows
        self.st = [stale.get(f"{r['season']}|{r['week']}|{r.get('pid')}") or {} for r in rows]

    def col(self, name):
        if name not in ALL_RK:
            return self.base.col(name)
        if name not in self.cache:
            import own_model as OM
            self.cache[name] = np.array([OM.value({name: s.get(name)}, name) if s.get(name) is not None else np.nan
                                         for s in self.st], float)
        return self.cache[name]

    def X(self, names, idx):
        return np.column_stack([self.col(n)[idx] for n in names])

    def present(self, names):
        key = ("__present",) + tuple(names)
        if key not in self.cache:
            self.cache[key] = np.array([all(s.get(n) is not None for n in names) for s in self.st], bool)
        return self.cache[key]


def base_walk(D, cols, extra=None, seasons=TARGETS, pcols=None):
    """own_model's walk-forward numbers on every trainable RB/WR/TE row, weeks 2..last, refitted weekly (as
    dev/bakeoff/setup_champ.walk). extra {pos: rank names}: the model with them, fitted on and serving rows that
    have every one of them (NEEDS); other rows take the rank-free model."""
    import calibrate as C
    import own_model as OM
    import own_model_eval as E
    out = np.full(D.n, np.nan)
    for s in seasons:
        for w in range(2, C.LAST_WEEK.get(s, 18) + 1):
            test_all = D.trainable & (D.season == s) & (D.week == w)
            train = (D.season < s) | ((D.season == s) & (D.week < w))
            for pos in SKILL:
                test = test_all & (D.pos == pos)
                if not test.any():
                    continue
                names = list(OM.FEATURES[pos])
                m0 = E.fit_np(D, cols, train, pos, s, names, OM.RIDGE.get(pos, 1.0))
                if m0 is not None:
                    out[test] = E.predict_np(D, cols, m0, test, pos)
                add = (extra or {}).get(pos)
                if add:
                    have = cols.present(add)
                    m1 = E.fit_np(D, cols, train & have, pos, s, names + list(add), OM.RIDGE.get(pos, 1.0))
                    pc = pcols or cols
                    t1 = test & pc.present(add)
                    if m1 is not None and t1.any():
                        out[t1] = E.predict_np(D, pc, m1, t1, pos)
    return out


def run_base():
    import own_model_eval as E
    rows, D = load_rows()
    cols = E.Cols(D)
    res = {}
    for name, extra in [("control", None)] + list(BASE_VARIANTS.items()):
        f = OUT / f"base_{name}.npy"
        if f.exists():
            res[name] = np.load(f)
            continue
        t = time.time()
        res[name] = base_walk(D, cols, extra)
        np.save(f, res[name])          # one file a variant: a stopped run keeps what it finished
        log(f"base {name}: {time.time() - t:.0f}s")
    keys = np.array([f"{r['season']}|{r['week']}|{r.get('pid')}" for r in rows])
    np.savez_compressed(OUT / "base.npz", keys=keys, **res)
    return res


def run_base_stale():
    """The Base with ranks served in the midweek state: fitted on the final-state history (as the live fit is),
    predicting with the rank a midweek build reads (build_stale)."""
    import own_model_eval as E
    rows, D = load_rows()
    cols = E.Cols(D)
    sc = StaleCols(cols, rows, load_stale())
    res = {}
    for name in ("A_wk", "A_all"):
        t = time.time()
        res[name + "_mid"] = base_walk(D, cols, BASE_VARIANTS[name], pcols=sc)
        log(f"base {name}_mid: {time.time() - t:.0f}s")
    keys = np.array([f"{r['season']}|{r['week']}|{r.get('pid')}" for r in rows])
    np.savez_compressed(OUT / "base_mid.npz", keys=keys, **res)
    return res


# ------------------------------------------------------------------------------------------------ scoring
def compare(y, a, b, season, clus, mask=None, seasons=TARGETS):
    """+ = b better. {season: (pct, z, n)}, pooled (pct, z), won-or-tied seasons, MAE a/b (pooled, equal weights)."""
    ok = ~np.isnan(a) & ~np.isnan(b) & ~np.isnan(y)
    if mask is not None:
        ok &= mask
    per = {}
    for s in seasons:
        k = ok & (season == s)
        n = int(k.sum())
        if n < 20:
            continue
        ea, eb = np.abs(a[k] - y[k]), np.abs(b[k] - y[k])
        d = ea - eb
        cl = clus[k]
        u, inv = np.unique(cl, return_inverse=True)
        sums = np.bincount(inv, weights=d - d.mean())
        se = math.sqrt(float((sums ** 2).sum())) / n * math.sqrt(len(u) / max(len(u) - 1, 1))
        per[s] = {"gain": float(d.mean()), "se": se, "mae_a": float(ea.mean()), "mae_b": float(eb.mean()), "n": n}
    if not per:
        return None
    ws = 1.0 / len(per)
    gain = sum(ws * v["gain"] for v in per.values())
    se = math.sqrt(sum((ws * v["se"]) ** 2 for v in per.values()))
    mae_a = sum(ws * v["mae_a"] for v in per.values())
    mae_b = sum(ws * v["mae_b"] for v in per.values())
    z = (0.0 if gain == 0 else None) if se == 0 else gain / se
    seas = {s: (v["gain"] / v["mae_a"], (0.0 if v["gain"] == 0 else None) if v["se"] == 0 else v["gain"] / v["se"],
                v["n"]) for s, v in per.items()}
    won = sum(1 for v in seas.values() if v[1] is not None and v[1] >= -1)
    return {"pct": gain / mae_a, "z": z, "seasons": seas, "won": won, "of": len(seas), "mae_a": mae_a,
            "mae_b": mae_b, "n": sum(v["n"] for v in per.values())}


def paths(c, targeted=None):
    """(2-SE pass, sound pass) under CLAUDE.md's adoption rules."""
    if c is None:
        return False, False
    s26 = c["seasons"].get(2026, (0, 0, 0))
    two = (c["z"] or 0) > 2 and c["pct"] >= 0.005 and c["won"] >= 4 and s26[0] >= 0
    tz = [c["z"] or 0, s26[1] or 0] + ([targeted["z"] or 0] if targeted else [])
    return two, all(z >= -1 for z in tz)


def fmt_c(c, show_seasons=True):
    if c is None:
        return "| n/a |"
    z = "n/a" if c["z"] is None else f"{c['z']:.1f}"
    s = " ".join(f"{100 * v[0]:+.2f}" for _, v in sorted(c["seasons"].items()))
    s26 = c["seasons"].get(2026)
    s25 = c["seasons"].get(2025)
    f = lambda v: "n/a" if v is None else f"{100 * v[0]:+.2f}% (z {v[1]:.1f})" if v[1] is not None else f"{100 * v[0]:+.2f}%"
    two, sound = paths(c)
    return (f"| {100 * c['pct']:+.2f}% (z {z}) | {c['won']}/{c['of']} | " + (f"{s} | " if show_seasons else "")
            + f"{f(s25)} | {f(s26)} | {'pass' if two else 'fail'} / {'pass' if sound else 'fail'} |")


HEAD = "| Variant | Pooled | Won/tied | 2021 .. 2026 (%) | 2025 | 2026 | 2-SE / sound |\n|---|---|---|---|---|---|---|"


# ------------------------------------------------------------------------------------------------ the blend frame
class Frame:
    """One position's graded blend rows (wf keys) joined to labels, Base rows and the Base walks."""

    def __init__(self, pos, rows, base):
        wf = json.loads(gzip.decompress((BT / f"{pos}.json.gz").read_bytes()))
        self.pos = pos
        self.S = wf["series"]
        keys = sorted(self.S["L2"], key=lambda k: (int(k.split("|")[0]), int(k.split("|")[1]), k))
        lab = {}
        for s in TARGETS:
            ids, c = read_lb(s)
            for j, k in enumerate(zip(ids["season"], ids["week"], ids["pid"])):
                lab[f"{k[0]}|{k[1]}|{k[2]}"] = (c["y_pts"][j], c["y_played"][j])
        byk = {f"{r['season']}|{r['week']}|{r.get('pid')}": r for r in rows if r["pos"] == pos}
        base = base if base is not None else {"keys": np.array([], str)}
        bk = {k: i for i, k in enumerate(base["keys"])}
        keep = [k for k in keys if k in byk and lab.get(k, (None, 0))[1] == 1 and lab[k][0] is not None]
        self.miss_rows = len(keys) - len(keep)
        self.keys = keep
        self.n = len(keep)
        self.season = np.array([int(k.split("|")[0]) for k in keep])
        self.week = np.array([int(k.split("|")[1]) for k in keep])
        self.y = np.array([lab[k][0] for k in keep], float)
        rr = [byk[k] for k in keep]
        self.rows = rr
        self.team = np.array([r.get("team") or "" for r in rr])
        self.clus = np.array([f"{r['season']}|{r['week']}|{r.get('team')}" for r in rr])
        self.col = lambda c: np.array([np.nan if r.get(c) is None else float(r[c]) for r in rr], float)
        try:
            st = load_stale()
            sr = [st.get(k) or {} for k in keep]
            self.scol = lambda c: np.array([np.nan if d.get(c) is None else float(d[c]) for d in sr], float)
        except OSError:
            self.scol = None
        self.ser = lambda n: np.array([np.nan if self.S.get(n, {}).get(k) is None else self.S[n][k] for k in keep], float)
        ix = np.array([bk.get(k, -1) for k in keep])
        self.base = {n: np.where(ix >= 0, v[np.maximum(ix, 0)], np.nan) for n, v in base.items() if n != "keys"}
        self.scrape = np.array([r.get("_scrape") or "" for r in rr])
        self.prev = np.array([r.get("_prev") or "" for r in rr])
        self.day = np.array([r.get("_day") or "" for r in rr])
        from datetime import date as _d
        self.age = np.array([(_d.fromisoformat(a) - _d.fromisoformat(b)).days if a and b else 99
                             for a, b in zip(self.day, self.scrape)])
        # the Base's walk-forward number: the stored champion (WR, TE: our control reproduces it to 1e-11), else our
        # control walk (RB's store keeps the champion on 87 rows only)
        st = self.ser("champ")
        self.champ0 = np.where(np.isnan(st), self.base.get("control", np.full(self.n, np.nan)), st)

    def shift(self, p):
        """Walk-forward median shift (dev/bakeoff/champcheck.shift): + the median residual of every earlier graded
        row (0 until 300), clipped at 0."""
        out = p.copy()
        res = self.y - p
        ok = ~np.isnan(p)
        for s in TARGETS:
            for w in sorted(set(self.week[self.season == s].tolist())):
                rows = (self.season == s) & (self.week == w) & ok
                past = ok & ((self.season < s) | ((self.season == s) & (self.week < w)))
                if past.sum() > SHIFT_MIN_ROWS:
                    out[rows] = np.maximum(p[rows] + float(np.median(res[past])), 0.0)
        return out

    def lean(self, p, champ):
        """The served line lean (blend_model.lean_weight_for: implied total; TE's QB-change lean)."""
        import blend_model as BM
        w = np.array([BM.lean_weight_for(r.get("implied"), self.pos, r) for r in self.rows])
        return np.where(np.isnan(champ), p, (1 - w) * p + w * champ), w

    def starters(self, p):
        top = np.zeros(self.n, bool)
        for s in TARGETS:
            for w in set(self.week[self.season == s].tolist()):
                k = np.where((self.season == s) & (self.week == w))[0]
                order = k[np.argsort(-np.nan_to_num(p[k], nan=-1))]
                top[order[:STARTERS[self.pos]]] = True
        return top

    def subsets(self, ref):
        c = self.col
        out = {"backups": c("om_lead") < 0.5, "returners": (c("om_back") == 1) | (c("nw_r_inj") == 1),
               "new team": c("om_newteam") == 1, "weeks 2-4": self.week <= 4, "starters": self.starters(ref),
               "teammate out": c("om_mate_out") == 1}
        return out


def read_lb(season):
    import features_store as FS
    return FS.read_table("lb", season, ["y_pts", "y_played"], root=BT)


def rank_basis(F, cols=("wk",), stale=False):
    """R3m's basis (dev/bakeoff/ranks/harness.r3_basis): log weekly rank, hinges at the knots, not-on-the-page,
    RB's backfield share; ("wk", "ros", "pre") adds ROS log rank + flag and the faded preseason log rank + flag."""
    from harness import KNOTS
    col = F.scol if stale else F.col
    l = col("ecr_wk_l")
    B = [l] + [np.maximum(l - k, 0.0) for k in KNOTS] + [col("ecr_wk_na")]
    if F.pos == "RB":
        B.append(col("om_rb_esh"))
    if "ros" in cols:
        B += [col("ecr_ros_l"), col("ecr_ros_na")]
    if "pre" in cols:
        B += [col("ecr_pre_fade"), col("ecr_pre_na")]
    return np.column_stack(B)


def rank_member(F, X, train_ok=None, lam=3.0, Xp=None):
    """R3m refitted each week on earlier graded rows with a weekly scrape (LAD-ridge, ramp weights), as
    dev/bakeoff/audit/fix_rank.r3m. Rows without a weekly scrape: NaN."""
    import data as D
    import engines as EN
    has = ~np.isnan(X[:, 0])
    ok = has if train_ok is None else has & train_ok
    Xp = X if Xp is None else Xp
    hp = ~np.isnan(Xp[:, 0])
    out = np.full(F.n, np.nan)
    for s in TARGETS:
        for w in sorted(set(F.week[F.season == s].tolist())):
            te = (F.season == s) & (F.week == w) & hp
            tr = ok & ((F.season < s) | ((F.season == s) & (F.week < w)))
            if not te.any() or tr.sum() < 200:
                continue
            wt = EN.norm_w(D.ramp_weights(F.season[tr], F.week[tr], s))
            Pp = EN.Prep(X[tr], wt)
            m = EN.lad(Pp.Z, F.y[tr], wt, [lam], EN.ridge(Pp.Z, F.y[tr], wt, [4.0 * lam]))[0]
            out[te] = np.maximum(EN.lin(m, Pp.apply(Xp[te])), 0.0)
    return out


def stack_champ_weight(F, export):
    """The RB this-week stack's weight on the champion per row (the export's split weights, averaged over the
    splits: blend_model.apply_spec). The walk-forward stack refits weekly; this uses today's weights."""
    import own_model as OM
    spec = export["recipes"]["this_week"]["ranked"]
    ci = spec["members"].index("champ")
    champ = F.champ0
    w = np.zeros(F.n)
    for rule, (wt, wf) in zip(spec["splits"], spec["weights"]):
        if rule == "lead":
            m = F.col("om_lead") >= 0.5
        elif rule == "early":
            m = F.col("om_g") < 4
        else:
            m = np.nan_to_num(champ) < 6.0
        w += np.where(m, wt[ci], wf[ci])
    return w / len(spec["splits"])


# ------------------------------------------------------------------------------------------------ blend runs
def served(F, champ, r3m=None, base_shifted=True, export_path=None):
    """The served this-week number per position from the walk-forward members, with `champ` as the Base member
    and `r3m` as the rank member (None: the stored one). Shift recomputed walk-forward; line lean on `champ`.
    export_path: the RB stack's export (None: RB_EXPORT, the checked-out file unless --rb-export names another)."""
    pos = F.pos
    L2, M1 = F.ser("L2"), F.ser("M1")
    if pos == "WR":
        raw = (L2 + M1) / 2
    elif pos == "TE":
        rm = F.ser("R3m") if r3m is None else r3m
        raw = np.where(np.isnan(rm), (champ + L2 + M1) / 3, (champ + L2 + M1 + np.nan_to_num(rm)) / 4)
    else:
        export = json.loads(Path(export_path or RB_EXPORT).read_text())
        wc = stack_champ_weight(F, export)
        spec = export["recipes"]["this_week"]["ranked"]
        wr = np.zeros(F.n)
        ri = spec["members"].index("R3m")
        for rule, (wt, wf) in zip(spec["splits"], spec["weights"]):
            if rule == "lead":
                m = F.col("om_lead") >= 0.5
            elif rule == "early":
                m = F.col("om_g") < 4
            else:
                m = np.nan_to_num(F.champ0) < 6.0
            wr += np.where(m, wt[ri], wf[ri])
        wr /= len(spec["splits"])
        r3, e3 = F.ser("R3"), F.ser("E3")
        stored_r = F.ser("R3m")
        rm = stored_r if r3m is None else r3m
        ranked = ~np.isnan(stored_r) & ~np.isnan(r3)
        dch = np.nan_to_num(champ - F.champ0)
        drm = np.nan_to_num(rm - stored_r)
        raw = np.where(ranked, r3 + wc * dch + wr * drm, e3 + wc * dch)
    out = F.shift(raw)
    out, _ = F.lean(out, champ)
    return out


def wr_variants(F, r3m, champ, gate=None):
    """Registry B: the WR rank member mixed into (L2 + M1)/2 at a weight, shifted and leaned as served."""
    import data as D
    blend = (F.ser("L2") + F.ser("M1")) / 2
    has = ~np.isnan(r3m) & (True if gate is None else gate)

    def mix(w):
        raw = np.where(has, (1 - w) * blend + w * np.nan_to_num(r3m), blend)
        return F.lean(F.shift(raw), champ)[0]
    out = {"a_full": mix(1 / 3), "b_shrunk": mix(0.25)}
    fresh = has & (F.scrape > F.prev)
    raw = np.where(fresh, (2 / 3) * blend + (1 / 3) * np.nan_to_num(r3m), blend)
    out["d_fresh"] = F.lean(F.shift(raw), champ)[0]
    # c: w = clip(a + b [s >= 2025], 0, 0.5), (a, b) chosen each week on earlier graded rows (ramp weights) by the
    # MAE of the mix with the shift it would have had (the median residual of those same rows).
    grid = np.round(np.arange(0.0, 0.5001, 0.025), 3)
    wts = np.full(F.n, np.nan)
    late = F.season >= 2025
    for s in TARGETS:
        for w in sorted(set(F.week[F.season == s].tolist())):
            te = (F.season == s) & (F.week == w)
            tr = (F.season < s) | ((F.season == s) & (F.week < w))
            tr &= ~np.isnan(blend)
            if tr.sum() < SHIFT_MIN_ROWS:
                wts[te] = 0.0
                continue
            rw = D.ramp_weights(F.season[tr], F.week[tr], s)
            yb, bb, rr, lt = F.y[tr], blend[tr], np.nan_to_num(r3m[tr]), late[tr] & has[tr]
            hh = has[tr]

            def loss(wv):
                p = np.where(hh, (1 - wv) * bb + wv * rr, bb)
                c = np.median(yb - p)
                return float((rw * np.abs(yb - np.maximum(p + c, 0.0))).sum())
            best_a = min(grid, key=lambda a: loss(np.full(tr.sum(), a)))
            if lt.any():
                bgrid = np.round(np.arange(-0.5, 0.5001, 0.025), 3)
                best_b = min(bgrid, key=lambda b: loss(np.where(lt, np.clip(best_a + b, 0, 0.5), best_a)))
                best_a2 = min(grid, key=lambda a: loss(np.where(lt, np.clip(a + best_b, 0, 0.5), a)))
                best_a = best_a2
            else:
                best_b = 0.0
            wts[te] = np.where(late[te], np.clip(best_a + best_b, 0, 0.5), best_a)
    raw = np.where(has, (1 - wts) * blend + wts * np.nan_to_num(r3m), blend)
    out["c_season"] = F.lean(F.shift(raw), champ)[0]
    return out, wts


def run_blend():
    rows, _ = load_rows()
    base = dict(np.load(OUT / "base.npz"))
    res = {"tables": {}, "notes": {}}
    for pos in SKILL:
        F = Frame(pos, rows, base)
        log(pos, "graded rows", F.n, "dropped", F.miss_rows)
        champ0 = F.champ0
        # control checks: our control Base walk reproduces the stored champion; the stored R3m (RB/TE) reproduced
        bc = F.base["control"]
        stc = F.ser("champ")
        k = ~np.isnan(bc) & ~np.isnan(stc)
        res["notes"][f"{pos}_champ_repro"] = {"max_abs": float(np.max(np.abs(bc[k] - stc[k]))), "rows": int(k.sum()),
                                              "mean_abs": float(np.mean(np.abs(bc[k] - stc[k])))}
        fresh3 = F.age <= 3
        res["notes"][f"{pos}_fresh3_share"] = {int(s): float(fresh3[F.season == s].mean()) for s in TARGETS}
        X = rank_basis(F)
        r3 = rank_member(F, X)
        if pos in ("RB", "TE"):
            st = F.ser("R3m")
            kk = ~np.isnan(st) & ~np.isnan(r3)
            res["notes"][f"{pos}_r3m_repro"] = {"mean_abs": float(np.mean(np.abs(st[kk] - r3[kk]))), "rows": int(kk.sum()),
                                                "corr": float(np.corrcoef(st[kk], r3[kk])[0, 1])}
        ctrl = served(F, champ0)
        tab = {"control": compare(F.y, ctrl, ctrl, F.season, F.clus)}
        # A: Base with ranks, alone (the fallback) and carried into the served recipe (champ member + lean)
        subs = F.subsets(ctrl)
        for name in BASE_VARIANTS:
            if pos != "RB" and name == "A_all_noesh":
                continue
            b = F.base[name]
            tab[f"Base alone {name}"] = compare(F.y, champ0, b, F.season, F.clus)
            sv = served(F, np.where(np.isnan(b), champ0, b))
            tab[f"served via Base {name}"] = compare(F.y, ctrl, sv, F.season, F.clus)
            for sn, m in subs.items():
                tab[f"served via Base {name} | {sn}"] = compare(F.y, ctrl, sv, F.season, F.clus, m)
                tab[f"Base alone {name} | {sn}"] = compare(F.y, champ0, b, F.season, F.clus, m)
        # post-registration: the Base's rank model only where the weekly scrape is at most 3 days old (the RB member's
        # live rule); elsewhere the rank-free Base. Its midweek state is today's number exactly.
        for name in ("A_wk", "A_all") + (("A_all_noesh",) if pos == "RB" else ()):
            b = np.where(fresh3 & ~np.isnan(F.base[name]), F.base[name], champ0)
            tab[f"Base alone {name} gate3"] = compare(F.y, champ0, b, F.season, F.clus)
            sv = served(F, b)
            tab[f"served via Base {name} gate3"] = compare(F.y, ctrl, sv, F.season, F.clus)
            for sn, m in subs.items():
                tab[f"served via Base {name} gate3 | {sn}"] = compare(F.y, ctrl, sv, F.season, F.clus, m)
        # C: the rank member with ROS + preseason
        Xx = rank_basis(F, ("wk", "ros", "pre"))
        r3x = rank_member(F, Xx)
        if pos in ("RB", "TE"):
            sv = served(F, champ0, r3m=np.where(np.isnan(F.ser("R3m")), np.nan, r3x))
            tab["R3x (member + ROS + pre)"] = compare(F.y, ctrl, sv, F.season, F.clus)
            for sn, m in subs.items():
                tab[f"R3x (member + ROS + pre) | {sn}"] = compare(F.y, ctrl, sv, F.season, F.clus, m)
            # the member re-fitted here (control for R3x: our R3m in place of the stored one)
            sv0 = served(F, champ0, r3m=np.where(np.isnan(F.ser("R3m")), np.nan, r3))
            tab["R3m refit here (reference)"] = compare(F.y, ctrl, sv0, F.season, F.clus)
            # A_all + R3x together
            b = F.base["A_all"]
            sv2 = served(F, np.where(np.isnan(b), champ0, b), r3m=np.where(np.isnan(F.ser("R3m")), np.nan, r3x))
            tab["A_all + R3x"] = compare(F.y, ctrl, sv2, F.season, F.clus)
            tab["R3x vs R3m refit here"] = compare(F.y, sv0, sv, F.season, F.clus)
        if pos == "WR":
            vs, wts = wr_variants(F, r3, champ0)
            for n, p in vs.items():
                tab[f"B {n}"] = compare(F.y, ctrl, p, F.season, F.clus)
                served_rank = ~np.isnan(r3) if n != "d_fresh" else (~np.isnan(r3) & (F.scrape > F.prev))
                tab[f"B {n} | rows served the rank"] = compare(F.y, ctrl, p, F.season, F.clus, served_rank)
                for sn, m in subs.items():
                    tab[f"B {n} | {sn}"] = compare(F.y, ctrl, p, F.season, F.clus, m)
            res["notes"]["c_season_weights"] = {int(s): {"pre2025": None} for s in TARGETS}
            for s in TARGETS:
                k = F.season == s
                res["notes"]["c_season_weights"][int(s)] = {"mean_w": float(np.nanmean(wts[k])),
                                                            "first": float(wts[k][0]), "last": float(wts[k][-1])}
            vg, _ = wr_variants(F, r3, champ0, gate=fresh3)
            for n in ("a_full", "b_shrunk", "c_season"):
                tab[f"B {n} gate3"] = compare(F.y, ctrl, vg[n], F.season, F.clus)
                for sn, m in subs.items():
                    tab[f"B {n} gate3 | {sn}"] = compare(F.y, ctrl, vg[n], F.season, F.clus, m)
            bg = np.where(fresh3 & ~np.isnan(F.base["A_all"]), F.base["A_all"], champ0)
            vgA, _ = wr_variants(F, r3, bg, gate=fresh3)
            tab["A_all gate3 + B c_season gate3"] = compare(F.y, ctrl, vgA["c_season"], F.season, F.clus)
            tab["A_all gate3 + B b_shrunk gate3"] = compare(F.y, ctrl, vgA["b_shrunk"], F.season, F.clus)
            vx, _ = wr_variants(F, r3x, champ0)
            tab["C R3x a_full"] = compare(F.y, ctrl, vx["a_full"], F.season, F.clus)
            tab["C R3x b_shrunk"] = compare(F.y, ctrl, vx["b_shrunk"], F.season, F.clus)
            b = F.base["A_all"]
            bb = np.where(np.isnan(b), champ0, b)
            vA, _ = wr_variants(F, r3, bb)
            tab["A_all + B b_shrunk"] = compare(F.y, ctrl, vA["b_shrunk"], F.season, F.clus)
            fresh = ~np.isnan(r3) & (F.scrape > F.prev)
            res["notes"]["WR_fresh_share"] = {int(s): float(fresh[F.season == s].mean()) for s in TARGETS}
            # leftover: slope of actual on log weekly rank given the served number
            res["notes"]["WR_leftover"] = leftover(F, ctrl)
        # midweek state (registered robustness view, not a selection): the rank a build before Friday's scrape reads
        if F.scol is not None:
            try:
                bm = dict(np.load(OUT / "base_mid.npz"))
                ix = {k: i for i, k in enumerate(bm["keys"])}
                jj = np.array([ix.get(k, -1) for k in F.keys])
                for name in ("A_wk_mid", "A_all_mid"):
                    b = np.where(jj >= 0, bm[name][np.maximum(jj, 0)], np.nan)
                    tab[f"Base alone {name}"] = compare(F.y, champ0, b, F.season, F.clus)
                    tab[f"served via Base {name}"] = compare(F.y, ctrl, served(F, np.where(np.isnan(b), champ0, b)),
                                                             F.season, F.clus)
            except OSError:
                pass
            r3s = rank_member(F, X, Xp=rank_basis(F, stale=True))
            if pos == "WR":
                vs, _ = wr_variants(F, r3s, champ0)
                for n in ("a_full", "b_shrunk"):
                    tab[f"B {n} (midweek)"] = compare(F.y, ctrl, vs[n], F.season, F.clus)
            else:
                sv = served(F, champ0, r3m=np.where(np.isnan(F.ser("R3m")), np.nan, r3s))
                tab["R3m always-on (midweek reference)"] = compare(F.y, ctrl, sv, F.season, F.clus)
        res["tables"][pos] = tab
    (OUT / "blend.json").write_text(json.dumps(res, default=str))
    return res


def leftover(F, p):
    """Per season: slope of (actual - served) on log weekly rank, with an intercept (points a log-rank)."""
    l = F.col("ecr_wk_l")
    out = {}
    for s in TARGETS:
        k = (F.season == s) & ~np.isnan(l) & ~np.isnan(p)
        A = np.column_stack([np.ones(k.sum()), l[k], p[k]])
        beta = np.linalg.lstsq(A, F.y[k] - p[k], rcond=None)[0]
        out[int(s)] = round(float(beta[1]), 3)
    return out


# ------------------------------------------------------------------------------------------------ source check
def _spearman(a, b):
    ra = np.argsort(np.argsort(a)).astype(float)
    rb = np.argsort(np.argsort(b)).astype(float)
    return float(np.corrcoef(ra, rb)[0, 1])


def run_source2():
    import ecr_hist as H
    from datetime import date
    rows, _ = load_rows()
    base = dict(np.load(OUT / "base.npz"))
    packed = H.load(H.TRAINING)
    out = {"cadence": {}, "age": {}, "signal": {}, "pages": {}, "stale": {}}
    for s in range(2020, 2027):
        ds = sorted(d for d in packed["wk"] if d[:4] == str(s) and d >= f"{s}-08-15")
        wd = defaultdict(int)
        for d in ds:
            wd[date.fromisoformat(d).strftime("%a")] += 1
        gaps = [(date.fromisoformat(b) - date.fromisoformat(a)).days for a, b in zip(ds, ds[1:])]
        out["cadence"][s] = {"scrapes": len(ds), "weekdays": dict(wd),
                             "gap_days": {g: gaps.count(g) for g in sorted(set(gaps))}}
        out["pages"][s] = {p: int(np.median([len(packed["wk"][d].get(p, {})) for d in ds])) if ds else None
                           for p in SKILL}
    for pos in SKILL:
        F = Frame(pos, rows, base)
        X = rank_basis(F)
        r3 = rank_member(F, X)
        blend0 = served(F, F.champ0)
        for s in TARGETS:
            k = F.season == s
            ages = np.array([(date.fromisoformat(d) - date.fromisoformat(sc)).days for d, sc in
                             zip(F.day[k], F.scrape[k]) if d and sc])
            lr = F.col("ecr_wk_l")[k]
            ok = ~np.isnan(lr)
            stale = (F.scrape[k] <= F.prev[k]) & (F.scrape[k] != "")
            out["age"].setdefault(pos, {})[s] = {"median": float(np.median(ages)) if len(ages) else None,
                                                 "share_le3": float((ages <= 3).mean()) if len(ages) else None,
                                                 "coverage": float(ok.mean()),
                                                 "stale_share": float(stale.mean())}
            # raw signal: Spearman(-rank, points) on rows with a rank; the member alone vs the served blend
            sp = _spearman(-lr[ok], F.y[k][ok])
            spb = _spearman(blend0[k][ok], F.y[k][ok])
            m_r = float(np.nanmean(np.abs(r3[k] - F.y[k])))
            m_b = float(np.mean(np.abs(blend0[k][ok] - F.y[k][ok])))
            # partial: does rank order points within the blend's own deciles? Spearman of residual vs -rank
            res = F.y[k][ok] - blend0[k][ok]
            out["signal"].setdefault(pos, {})[s] = {"spearman_rank": round(sp, 3), "spearman_blend": round(spb, 3),
                                                    "mae_member": round(m_r, 3), "mae_blend": round(m_b, 3),
                                                    "resid_spearman": round(_spearman(-lr[ok], res), 4)}
        out["leftover_" + pos] = leftover(F, blend0)
    (OUT / "source.json").write_text(json.dumps(out, default=str))
    return out


# ------------------------------------------------------------------------------------------------ trade tags
def run_tags(gap=6, ahead=4):
    """Buy low / sell high (the removed trade_tools tags): FantasyPros' ROS rank `gap`+ places better than our rank
    (by the served number, within position that week). Is our number too low on those players over his next `ahead`
    games (actual - served, mean), and too high on sell-high ones?"""
    rows, _ = load_rows()
    base = dict(np.load(OUT / "base.npz"))
    out = {}
    for pos in SKILL:
        F = Frame(pos, rows, base)
        p = served(F, F.champ0)
        ros_l = F.col("ecr_ros_l")
        ros_na = F.col("ecr_ros_na")
        ours = np.zeros(F.n)
        fp = np.full(F.n, np.nan)
        for s in TARGETS:
            for w in set(F.week[F.season == s].tolist()):
                k = np.where((F.season == s) & (F.week == w))[0]
                ours[k[np.argsort(-p[k])]] = np.arange(1, len(k) + 1)
                rk = np.where(ros_na[k] == 0, np.exp(ros_l[k]), np.nan)
                fp[k] = rk
        pid = np.array([k.split("|")[2] for k in F.keys])
        idx = defaultdict(list)
        for i in range(F.n):
            idx[(F.season[i], pid[i])].append(i)
        fut = np.full(F.n, np.nan)
        futp = np.full(F.n, np.nan)
        for lst in idx.values():
            lst.sort(key=lambda i: F.week[i])
            for j, i in enumerate(lst):
                nx = lst[j + 1:j + 1 + ahead]
                if len(nx) == ahead:
                    fut[i] = F.y[nx].mean()
                    futp[i] = p[nx].mean()
        top = ours <= 3 * STARTERS[pos]
        ok = ~np.isnan(fut) & ~np.isnan(fp) & top
        res = fut - futp
        buy = ok & (ours - fp >= gap)
        sell = ok & (fp - ours >= gap)
        rest = ok & ~buy & ~sell
        d = {}
        for name, m in (("buy_low", buy), ("sell_high", sell), ("neither", rest)):
            v = res[m]
            cl = F.clus[m]
            u, inv = np.unique(cl, return_inverse=True)
            sums = np.bincount(inv, weights=v - v.mean()) if len(v) else np.array([0.0])
            se = math.sqrt(float((sums ** 2).sum())) / max(len(v), 1)
            d[name] = {"n": int(m.sum()), "resid": round(float(v.mean()), 3) if len(v) else None,
                       "se": round(se, 3),
                       "by_season": {int(s): round(float(res[m & (F.season == s)].mean()), 2)
                                     for s in TARGETS if (m & (F.season == s)).sum() >= 10}}
        out[pos] = d
    (OUT / "tags.json").write_text(json.dumps(out))
    return out


def run_tables():
    """Markdown tables from blend.json (printed; pasted into reports/research_ranks_back.md)."""
    res = json.loads((OUT / "blend.json").read_text())
    print("Notes:", json.dumps(res["notes"]))
    for pos, tab in res["tables"].items():
        print(f"\n### {pos}\n\n{HEAD}")
        for name, c in tab.items():
            if c is None:
                continue
            c["seasons"] = {int(k): v for k, v in c["seasons"].items()}
            if " | " in name:
                continue
            print(f"| {name} " + fmt_c(c))
        print(f"\n#### {pos} subsets (pooled %, z; 2026)\n")
        subs = defaultdict(dict)
        for name, c in tab.items():
            if c is None or " | " not in name:
                continue
            v, sn = name.split(" | ")
            s26 = c["seasons"].get(2026) or c["seasons"].get("2026")
            subs[v][sn] = f"{100 * c['pct']:+.2f}% ({'n/a' if c['z'] is None else round(c['z'], 1)}; " + \
                (f"{100 * s26[0]:+.1f}%)" if s26 else "n/a)")
        cols = sorted({k for d in subs.values() for k in d})
        print("| Variant | " + " | ".join(cols) + " |\n|---|" + "---|" * len(cols))
        for v, d in subs.items():
            print(f"| {v} | " + " | ".join(d.get(k, "") for k in cols) + " |")


def rb_export_arg(argv):
    """argv without `--rb-export PATH`, setting RB_EXPORT when it is given."""
    global RB_EXPORT
    argv = list(argv)
    if "--rb-export" in argv:
        i = argv.index("--rb-export")
        RB_EXPORT = Path(argv[i + 1])
        del argv[i:i + 2]
    return argv


def main(argv):
    argv = rb_export_arg(argv)
    cmd = argv[1] if len(argv) > 1 else "all"
    if cmd in ("rows", "all"):
        build_rows()
    if cmd in ("stale", "all"):
        build_stale()
    if cmd in ("base", "all"):
        run_base()
    if cmd in ("base_mid", "all"):
        run_base_stale()
    if cmd in ("blend", "all"):
        run_blend()
    if cmd in ("source", "all"):
        run_source2()
    if cmd in ("tags", "all"):
        run_tags()
    if cmd in ("tables", "all"):
        run_tables()


if __name__ == "__main__":
    main(sys.argv)
