"""DEF calibration, task 1: locate the bias (research only; nothing live reads this file).

    python scripts/dev/defcalib/measure.py walk      # once: the served DEF walk 2013-26 -> .cache/defcalib/
    python scripts/dev/defcalib/measure.py           # the tables, from the cached control (under 2 minutes)
    python scripts/dev/defcalib/measure.py --record  # the same + the registered diagnostic live_walk_gap recorded

Registry: reports/registry/def_calibration_20270102.jsonl (idea def_calibration). No candidate fix is scored here.

THE CONTROL is the DEF number as served on main today: own_model Base (OM.FEATURES["DEF"], mean + median shift,
CALIB_MODE interp), derived_kdef ON (NQ_VET_STARTS 1), derived_calib RIDGE DEF 100, FIELDS_VERSION as on main,
walked by own_model_eval.walk_window on history_window.Window("wide"). Three things differ from kd_walk.Lab():
  - derived_kdef stays ON (Lab holds it off);
  - the wide rows (.cache/longhist, 2012-2020) store def_nq_late at NQ_VET_STARTS 16, so that field is re-made at 1
    for them with def_priors.nq_col (the K/DEF priors job's own code); today's rows already store it at 1;
  - calibrate.LAST_WEEK[2026] is 12 on main, but .cache/matrix_rows_2026_13..16.json exist: they are loaded here,
    in this process only, with their om_*/def_* fields made by own_model.add_fields. Nothing shared is rewritten:
    the private rows go to .cache/defcalib/.
Writes only .cache/defcalib/ and reports/research_def_calibration.json (+ the registry line with --record).
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import os
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / ".cache" / "defcalib"
os.environ["KDP_OUT"] = str(OUT)          # kd_walk's folder: nothing under .cache/kdefpriors is written
os.environ["STAGE11_OUT"] = str(OUT)
for _d in ("scripts", "scripts/dev/longhist", "scripts/dev/seasonwt", "scripts/dev/kdefpriors"):
    if str(ROOT / _d) not in sys.path:
        sys.path.insert(0, str(ROOT / _d))

import numpy as np  # noqa: E402

REPORT = ROOT / "reports" / "research_def_calibration.json"
REGISTRY = ROOT / "reports" / "registry" / "def_calibration_20270102.jsonl"
CONTROL = OUT / "control_DEF_served.npy"
KEYS = OUT / "control_DEF_served_keys.json"
META = OUT / "def_rows.json.gz"
OLD = ROOT / ".cache" / "kdefpriors" / "control_DEF.npy"     # the pre-28-Dec control (read only)
SEASON = 2026
LAST_2026 = 16                 # the last 2026 week with a row file in .cache
THIN = 300
MOVE = 0.05
LEDGER_REF = "ledger/ledger"
OWN_SWITCH = "2026-11-26T11:59:00Z"      # matrix before, own_model after (13:59 SAST)
SLEEPER_TEAM = {"LAR": "LA"}             # Sleeper's team id -> the rows'
GROUPS = ("sack", "int", "fum", "td", "safety", "block", "pa", "other")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ====================================================================== the walk (run once)
def private_rows(E, C, OM):
    """own_model_eval.augmented_rows for this process's weeks (2026 to LAST_2026). The shared cache is read, never
    written: its rows (2026 Weeks 2-12, fields made under today's switches) are reused when its key is today's,
    and only the extra weeks' fields are made here."""
    import hashlib
    import derived_kdef
    import derived_qbstat
    assert derived_kdef.ON, "derived_kdef must be on (today's served DEF number)"
    src = hashlib.sha256(b"".join((ROOT / "scripts" / f).read_bytes()
                                  for f in ("own_model.py", "news.py", "status.py"))).hexdigest()[:16]

    def sig(rows):
        s = (f"{len(rows)}|{sum(1 for r in rows if r.get('actual') is not None)}|{OM.NEW_FIELDS}|{OM.FIELDS_VERSION}"
             f"|{src}")
        s += derived_kdef.state() and f"|kdef:{derived_kdef.state()}"
        s += derived_qbstat.stamp() and f"|qbstat:{derived_qbstat.stamp()}"
        return s

    main_last = C.LAST_WEEK[SEASON]
    base = C.load_rows()                                   # as main: 2026 to Week main_last
    got = json.loads(gzip.decompress((E.CACHE / "own_model_rows.json.gz").read_bytes()))
    if got.get("sig") != sig(base):
        raise SystemExit("the shared own_model_rows cache is not under today's switches; not rebuilt here (shared)")
    rows = got["rows"]
    extra = []
    for w in range(main_last + 1, LAST_2026 + 1):
        p = E.CACHE / f"matrix_rows_{SEASON}_{w:02d}.json"
        if p.exists():
            extra.extend(json.loads(p.read_text()))
    hist, ids = E.history_from_cache(), E.sleeper_to_gsis()
    gid = lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or "")   # noqa: E731
    try:
        derived_qbstat.overlay(extra, E.CACHE, gid)
    except Exception as e:                                 # QB rows only; DEF never reads qb_own
        log("qbstat overlay skipped on the extra weeks:", type(e).__name__, str(e)[:80])
    by = defaultdict(list)
    for r in extra:
        by[(r["season"], r["week"])].append(r)
    for _, rs in sorted(by.items()):
        OM.add_fields(rs, hist, gid)
    C.LAST_WEEK[SEASON] = LAST_2026                        # this process only: proto_weeks now walks to Week 16
    return rows, extra


def sleeper_def_lines(cache: Path, seasons) -> dict:
    """{(season, week, team): Sleeper stat line} from the cached stats files (read only)."""
    out = {}
    for s in seasons:
        for w in range(1, 19):
            p = cache / f"sleeper_root_stats_nfl_{s}_{w}_season_type_regular.json"
            if not p.exists():
                continue
            for r in json.loads(p.read_text()):
                pid = r.get("player_id") or ""
                if pid and not pid.isdigit() and r.get("stats"):
                    out[(s, w, SLEEPER_TEAM.get(pid, pid))] = r["stats"]
    return out


def group_of(key: str) -> str:
    if key.startswith("pts_allow"):
        return "pa"
    if "td" in key:
        return "td"
    if key in ("sack",):
        return "sack"
    if key in ("int",):
        return "int"
    if key in ("fum_rec", "def_st_fum_rec", "ff", "def_st_ff"):
        return "fum"
    if key == "safe":
        return "safety"
    if key == "blk_kick":
        return "block"
    return "other"


def components(st: dict, scoring: dict) -> dict:
    """Points by component group and the raw counts, on the league's settings."""
    pts = {g: 0.0 for g in GROUPS}
    for k, v in st.items():
        if k in scoring and isinstance(v, (int, float)) and scoring[k]:
            pts[group_of(k)] += v * scoring[k]
    cnt = {"sack": st.get("sack", 0.0), "int": st.get("int", 0.0), "fum_rec": st.get("fum_rec", 0.0),
           "td": st.get("def_td", 0.0) + st.get("def_st_td", 0.0), "safe": st.get("safe", 0.0),
           "blk_kick": st.get("blk_kick", 0.0), "pts_allow": st.get("pts_allow")}
    return {"pts": {g: round(v, 2) for g, v in pts.items()}, "cnt": cnt, "total": round(sum(pts.values()), 2)}


def walk():
    import calibrate as C
    import history_window as HW
    import own_model as OM
    import own_model_eval as E
    import protocol as P
    import derived_calib
    import derived_kdef
    import fs_facts
    OUT.mkdir(parents=True, exist_ok=True)
    t = time.time()
    rows, extra = private_rows(E, C, OM)
    n_main = len(rows)
    allrows = list(rows) + extra + E.wide_rows()
    D = C.Data(allrows, C.opponents())
    D.is_wide = np.array([bool(r.get("_wide")) for r in allrows])
    cols = E.Cols(D)
    W = HW.Window("wide")
    log(f"rows {D.n}: main {n_main}, extra 2026 weeks {len(extra)}, wide {int(D.is_wide.sum())} ({time.time() - t:.0f}s)")

    # def_nq_late at today's NQ_VET_STARTS on the wide rows (stored at 16 there)
    import def_priors as DP

    class Shim:
        pass
    shim = Shim()
    shim.rows, shim.cols = allrows, cols
    nq_served = derived_kdef.get("own_model.NQ_VET_STARTS", OM.NQ_VET_STARTS)   # 1 while derived_kdef is on
    remade = DP.nq_col(shim, nq_served)
    stored = cols.col(DP.FIELD)
    isdef = D.pos == "DEF"
    today_bad = int((np.nan_to_num(remade) != np.nan_to_num(stored))[isdef & ~D.is_wide].sum())
    wide_flips = int((np.nan_to_num(remade) != np.nan_to_num(stored))[isdef & D.is_wide].sum())
    for n in OM.FEATURES["DEF"]:
        cols.col(n)
    cols.cache[DP.FIELD] = np.where(D.is_wide, remade, stored)
    settings = {"features": list(OM.FEATURES["DEF"]), "fit_mode": OM.FIT_MODE["DEF"], "calib_mode": OM.CALIB_MODE,
                "calib_edges": list(OM.CALIB_EDGES), "ridge": OM.ridge("DEF"), "derived_kdef_on": derived_kdef.ON,
                "NQ_VET_STARTS": nq_served, "derived_calib_ridge_on": derived_calib.ON.get("own_model.RIDGE"),
                "fields_version": OM.FIELDS_VERSION, "nq_today_rows_remade_differs": today_bad,
                "nq_wide_rows_flipped_16_to_1": wide_flips, "weeks_2026": [2, LAST_2026]}
    log("settings", json.dumps(settings))
    pred = E.walk_window(D, cols, lambda p: OM.FEATURES[p], W, positions=("DEF",))
    use = D.graded & E.scored_rows(D, W) & isdef & np.isin(D.season, list(P.seasons_for("DEF", wide=True)))
    use &= ~np.isnan(pred)
    log(f"walked: {int(use.sum())} scored DEF rows ({time.time() - t:.0f}s)")

    # the pre-28-Dec control (kd_walk.Lab's rows = main's rows + the wide rows, in that order)
    old = np.full(D.n, np.nan)
    if OLD.exists():
        o = np.load(OLD)
        if len(o) == n_main + int(D.is_wide.sum()):
            old[:n_main] = o[:n_main]
            old[n_main + len(extra):] = o[n_main:]
        else:
            log("pre-28-Dec control has another row count; left out", len(o))

    # spot check: own_model's own fit and predict (pure Python) on 5 rows
    spot = []
    picks = [(2026, 16), (2026, 14), (2024, 10), (2022, 5), (2021, 3)]
    for s, w in picks:
        idx = [i for i in np.where(use & (D.season == s) & (D.week == w))[0]][:1]
        if not idx:
            continue
        i = idx[0]
        train = [allrows[j] for j in np.where(~D.is_wide & ((D.season < s) | ((D.season == s) & (D.week < w))))[0]
                 if allrows[j].get("pos") == "DEF"]
        m = OM.fit(train, "DEF", s)
        v, _ = OM.predict(m, allrows[i])
        spot.append({"season": s, "week": w, "team": allrows[i]["team"], "walk": float(pred[i]), "own_model": v,
                     "diff": None if v is None else float(pred[i]) - v})
    log("spot check", json.dumps(spot))

    # the control's own pick-right on close pairs, per season (served and pre-28-Dec)
    import kd_walk as KD
    import pairwise as PW

    def hits(p, m):
        per = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
        for (s, _), v in KD.group_hits(D, p, m, PW.CLOSE).items():
            for k in range(4):
                per[s][k] += v[k]
        return {str(s): {"close_pairs": int(v[0]), "close_rate": v[1] / v[0] if v[0] else None,
                         "pairs": int(v[2]), "rate": v[3] / v[2] if v[2] else None} for s, v in sorted(per.items())}
    pick = {"close": PW.CLOSE, "served": hits(pred, use), "pre28": hits(old, use & ~np.isnan(old)),
            "served_on_pre28_rows": hits(pred, use & ~np.isnan(old))}

    # per-row facts for the cuts
    home, score = {}, {}
    with (E.CACHE / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            if g["game_type"] != "REG" or not g.get("home_score"):
                continue
            s, w = int(g["season"]), int(g["week"])
            try:
                hs, as_ = float(g["home_score"]), float(g["away_score"])
            except ValueError:
                continue
            home[(s, w, g["home_team"])], home[(s, w, g["away_team"])] = 1, 0
            score[(s, w, g["home_team"])], score[(s, w, g["away_team"])] = as_, hs      # points the defence allowed
    scoring = fs_facts.league_scoring(E.CACHE)
    lines = sleeper_def_lines(E.CACHE, range(2020, SEASON + 1))
    out = []
    for i in np.where(use)[0]:
        r = allrows[i]
        k = (int(r["season"]), int(r["week"]), r["team"])
        st = lines.get(k)
        out.append({"season": k[0], "week": k[1], "team": k[2], "actual": float(D.actual[i]), "served": float(pred[i]),
                    "pre28": None if np.isnan(old[i]) else float(old[i]), "cluster": str(D.cluster[i]),
                    "home": home.get(k), "pa": score.get(k), "opp_implied": r.get("opp_implied"),
                    "implied": r.get("implied"), "spread": r.get("spread"), "model": r.get("model"),
                    "def_nq": r.get("def_nq"), "def_nq_late": float(cols.cache[DP.FIELD][i]),
                    "def_nq_r1": r.get("def_nq_r1"), "def_opp_starts": r.get("def_opp_starts"),
                    "elim_late": r.get("elim_late"), "wind": r.get("wind"), "opp_qb": r.get("opp_qb"),
                    "comp": components(st, scoring) if st else None})
    np.save(CONTROL, np.array([r["served"] for r in out]))
    KEYS.write_text(json.dumps([[r["season"], r["week"], r["team"], r["actual"]] for r in out]))
    META.write_bytes(gzip.compress(json.dumps({"settings": settings, "spot": spot, "pick": pick, "rows": out,
                                               "made": datetime.now(timezone.utc).isoformat()}).encode(), 6))
    log(f"saved {CONTROL.name}, {KEYS.name}, {META.name}: {len(out)} rows ({time.time() - t:.0f}s)")


# ====================================================================== the tables (from the cached control)
def cell(rows, num="served") -> dict:
    """n, share above (ties half), z against 50% (binomial and clustered by season-week), mean and median signed
    error (scored - ours), MAE."""
    rs = [r for r in rows if r.get(num) is not None]
    n = len(rs)
    if not n:
        return {"n": 0}
    e = np.array([r["actual"] - r[num] for r in rs])
    ind = np.where(e > 0, 1.0, np.where(e == 0, 0.5, 0.0))
    rate = float(ind.mean())
    g = defaultdict(float)
    ge = defaultdict(float)
    for r, x, y in zip(rs, ind - 0.5, e - e.mean()):
        g[(r["season"], r["week"])] += x
        ge[(r["season"], r["week"])] += y
    se_c = math.sqrt(sum(v * v for v in g.values())) / n
    if len(g) < 2:                       # one season-week (a single week's cell): the binomial SE, said in the report
        se_c = math.sqrt(0.25 / n)
    se_m = math.sqrt(sum(v * v for v in ge.values())) / n
    return {"n": n, "share": rate, "z": (rate - 0.5) / math.sqrt(0.25 / n),
            "se_sw": se_c, "z_sw": (rate - 0.5) / se_c if se_c else None,
            "mean_err": float(e.mean()), "mean_err_se_sw": se_m, "med_err": float(np.median(e)),
            "mae": float(np.abs(e).mean()), "thin": n < THIN, "season_weeks": len(g)}


def pooled_equal(per: dict) -> dict:
    """Equal season weight over the seasons with rows."""
    ss = [s for s in per if per[s].get("n")]
    k = len(ss)
    if not k:
        return {"n": 0}
    share = sum(per[s]["share"] for s in ss) / k
    se = math.sqrt(sum(per[s]["se_sw"] ** 2 for s in ss)) / k
    return {"n": sum(per[s]["n"] for s in ss), "seasons": k, "share": share, "se_sw": se,
            "z_sw": (share - 0.5) / se if se else None,
            "mean_err": sum(per[s]["mean_err"] for s in ss) / k, "med_err": sum(per[s]["med_err"] for s in ss) / k,
            "mae": sum(per[s]["mae"] for s in ss) / k}


def by_season(rows, num="served") -> dict:
    per = {}
    for s in sorted({r["season"] for r in rows}):
        per[str(s)] = cell([r for r in rows if r["season"] == s], num)
    return per


def cut(rows, key, order=None) -> dict:
    """{label: {all: cell 2013-26, six: cell 2021-26, s2026: cell}} for a row -> label function."""
    lab = defaultdict(list)
    for r in rows:
        k = key(r)
        if k is not None:
            lab[k].append(r)
    names = order or sorted(lab)
    return {str(k): {"all": cell(lab.get(k, [])), "six": cell([r for r in lab.get(k, []) if r["season"] >= 2021]),
                     "s2026": cell([r for r in lab.get(k, []) if r["season"] == SEASON])} for k in names}


def band(w):
    return "1-6" if w <= 6 else "7-12" if w <= 12 else "13+"


def pa_tier(p):
    if p is None:
        return None
    for hi, name in ((0, "0"), (6, "1-6"), (13, "7-13"), (20, "14-20"), (27, "21-27"), (34, "28-34")):
        if p <= hi:
            return name
    return "35+"


def oi_band(v):
    if v is None:
        return None
    return "<17" if v < 17 else "17-20" if v < 20 else "20-23" if v < 23 else "23-26" if v < 26 else "26+"


def qb_status(r):
    if r.get("def_nq_late") == 1.0:
        return "new starter, late (def_nq_late)"
    if r.get("def_nq") == 1.0:
        return "new starter, other (def_nq)"
    return "expected starter"


def f(x, d=3, sign=False):
    if x is None:
        return "-"
    return f"{x:+.{d}f}" if sign else f"{x:.{d}f}"


def line(name, c) -> str:
    if not c.get("n"):
        return f"{name:<34} n 0"
    return (f"{name:<34} n {c['n']:>5} share {f(c['share'])} z_sw {f(c.get('z_sw'), 2, True):>6} z {f(c.get('z'), 2, True):>6} "
            f"mean {f(c['mean_err'], 2, True):>6} med {f(c['med_err'], 2, True):>6} MAE {f(c['mae'], 2)}"
            f"{'  thin' if c.get('thin') else ''}")


def component_table(rows) -> dict:
    out = {}
    for s in sorted({r["season"] for r in rows}):
        rs = [r for r in rows if r["season"] == s and r.get("comp")]
        if not rs:
            out[str(s)] = {"n": 0}
            continue
        n = len(rs)
        tot = sum(r["comp"]["total"] for r in rs) / n
        pts = {g: sum(r["comp"]["pts"][g] for r in rs) / n for g in GROUPS}
        cnt = {k: sum((r["comp"]["cnt"][k] or 0.0) for r in rs) / n for k in ("sack", "int", "fum_rec", "td", "safe",
                                                                            "blk_kick", "pts_allow")}
        match = sum(abs(r["comp"]["total"] - r["actual"]) < 0.011 for r in rs) / n
        out[str(s)] = {"n": n, "total": tot, "pts": pts, "cnt": cnt, "lines_equal_actual": match,
                       "share": {g: (pts[g] / tot if tot else None) for g in GROUPS}}
    return out


def git(*a) -> str:
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def ledger_part(walk_rows, keep_rows: bool = False) -> dict:
    import grade_ledger as GL
    import own_model_eval as E
    import fs_facts
    scoring = fs_facts.league_scoring(E.CACHE)
    weeks = GL.load_weeks(SEASON, git_ref=LEDGER_REF)
    by_walk = {(r["week"], r["team"]): r for r in walk_rows if r["season"] == SEASON}
    rows, pend, no_stats = [], [], []
    for w in sorted(weeks):
        p = E.CACHE / f"sleeper_root_stats_nfl_{SEASON}_{w}_season_type_regular.json"
        if not p.exists():
            no_stats.append(w)
            continue
        stats = {r["player_id"]: r.get("stats") or {} for r in json.loads(p.read_text()) if r.get("player_id")}
        now = datetime.fromtimestamp(p.stat().st_mtime, timezone.utc)      # graded as of the cached stats file
        for pid, (grp, e) in sorted(GL.wide_entries(weeks[w]).items()):
            if e.get("pos") != "DEF":
                continue
            got = GL.entry_row(SEASON, w, pid, e, stats, scoring, now)
            if got is None:
                continue
            kind, row = got
            if kind == "pending":
                pend.append({"week": w, "team": pid, "why": row.get("why")})
                continue
            h = row.get("healthy_pts")
            row["med"] = h if h is not None else row.get("projection")      # nerd_report.served_median
            row["group"] = grp
            row["model_pub"] = ("own_model" if row.get("own_model") else "matrix" if row.get("own_model") is False
                                else "unknown")
            row["factors"] = {x["factor"]: x.get("value") for x in ((e.get("matrix") or {}).get("factors") or [])}
            row["intercept"] = (e.get("matrix") or {}).get("intercept")
            wr = by_walk.get((w, SLEEPER_TEAM.get(pid, pid)))
            row["walk"] = wr["served"] if wr else None
            row["walk_actual"] = wr["actual"] if wr else None
            row["walk_fields"] = {k: wr.get(k) for k in ("model", "opp_implied", "elim_late", "wind", "def_nq_late")} if wr else None
            rows.append(row)

    def coin(rs, num="med"):
        rs = [r for r in rs if r.get("played") and r.get(num) is not None]
        n = len(rs)
        if not n:
            return {"n": 0}
        e = np.array([r["actual"] - r[num] for r in rs])
        k = float(((e > 0) + 0.5 * (e == 0)).sum())
        return {"n": n, "share": k / n, "z": (k / n - 0.5) / math.sqrt(0.25 / n), "mean_err": float(e.mean()),
                "med_err": float(np.median(e)), "mae": float(np.abs(e).mean())}
    per_week = {str(w): {**coin([r for r in rows if r["week"] == w]),
                         "published_by": dict(_count(r["model_pub"] for r in rows if r["week"] == w)),
                         "groups": dict(_count(r["group"] for r in rows if r["week"] == w))}
                for w in sorted({r["week"] for r in rows})}
    both = [r for r in rows if r.get("played") and r.get("walk") is not None and r.get("med") is not None]
    gap = np.array([r["med"] - r["walk"] for r in both]) if both else np.array([])
    act = sum(abs(r["actual"] - r["walk_actual"]) < 0.011 for r in both)
    ex = sorted(both, key=lambda r: -abs(r["med"] - r["walk"]))[:5]
    live = {
        "n": len(both), "mean_gap": float(gap.mean()) if len(gap) else None,
        "median_gap": float(np.median(gap)) if len(gap) else None,
        "share_abs_0.25": float((np.abs(gap) >= 0.25).mean()) if len(gap) else None,
        "share_abs_1.0": float((np.abs(gap) >= 1.0).mean()) if len(gap) else None,
        "mean_abs_gap": float(np.abs(gap).mean()) if len(gap) else None,
        "actual_equal": act, "coin_published": coin(both, "med"), "coin_walk": coin(both, "walk"),
        "per_week": {str(w): {"n": len([r for r in both if r["week"] == w]),
                              "mean_gap": float(np.mean([r["med"] - r["walk"] for r in both if r["week"] == w])),
                              "coin_published": coin([r for r in both if r["week"] == w], "med"),
                              "coin_walk": coin([r for r in both if r["week"] == w], "walk")}
                     for w in sorted({r["week"] for r in both})},
        "examples": [{"week": r["week"], "team": r["team"], "opp": r.get("opp"), "published": r["med"],
                      "walk": round(r["walk"], 2), "actual": r["actual"], "published_at": r.get("published_at"),
                      "kickoff_utc": r.get("kickoff_utc"), "ledger_inputs": r["factors"],
                      "ledger_intercept": r["intercept"], "walk_inputs": r["walk_fields"]} for r in ex],
    }
    # the inputs side by side on every matched row: which one differs live against the walk
    diffs = defaultdict(list)
    for r in both:
        for k in ("model", "opp_implied", "elim_late", "wind", "def_nq_late"):
            a, b = r["factors"].get(k), (r["walk_fields"] or {}).get(k)
            if a is not None and b is not None:
                diffs[k].append(float(a) - float(b))
    live["input_gaps"] = {k: {"n": len(v), "mean": float(np.mean(v)), "mean_abs": float(np.mean(np.abs(v))),
                              "share_differs": float(np.mean(np.abs(np.array(v)) > 0.05))} for k, v in diffs.items()}
    icpt = [r["intercept"] for r in both if r.get("intercept") is not None]
    calib = [r["factors"].get("calib") for r in both if r["factors"].get("calib") is not None]
    live["ledger_intercept_mean"] = float(np.mean(icpt)) if icpt else None
    live["ledger_calib_mean"] = float(np.mean(calib)) if calib else None
    if keep_rows:                      # score.py (task 2): the graded ledger rows themselves, nothing summarised
        return {"rows": rows}
    return {"ref": git("rev-parse", "--short", LEDGER_REF).strip(), "weeks_held": sorted(weeks),
            "weeks_without_cached_stats": no_stats, "season": coin(rows), "season_to_week_16": coin([r for r in rows if r["week"] <= 16]), "per_week": per_week,
            "own_model_rows": coin([r for r in rows if r["model_pub"] == "own_model"]),
            "matrix_rows": coin([r for r in rows if r["model_pub"] != "own_model"]),
            "pending": len(pend), "pending_weeks": dict(_count(str(p["week"]) for p in pend)),
            "switch_utc": OWN_SWITCH, "live_walk_gap": live}


def _count(it):
    c = defaultdict(int)
    for x in it:
        c[x] += 1
    return sorted(c.items())


def tables(record: bool = False) -> dict:
    t = time.time()
    meta = json.loads(gzip.decompress(META.read_bytes()))
    rows = meta["rows"]
    ctl = np.load(CONTROL)
    assert len(ctl) == len(rows) and all(abs(a - r["served"]) < 1e-12 for a, r in zip(ctl, rows))
    six = [r for r in rows if r["season"] >= 2021]
    res = {"settings": meta["settings"], "spot_check": meta["spot"], "made": meta["made"], "thin_under": THIN}

    # ---- the two controls
    both = [r for r in rows if r.get("pre28") is not None]
    d = np.array([r["served"] - r["pre28"] for r in both])
    res["controls"] = {
        "rows_served": len(rows), "rows_also_pre28": len(both),
        "rows_differ_0.05": int((np.abs(d) >= MOVE).sum()), "share_differ_0.05": float((np.abs(d) >= MOVE).mean()),
        "mean_diff": float(d.mean()), "mean_abs_diff": float(np.abs(d).mean()),
        "pre28": {"all": cell(both, "pre28"), "six": cell([r for r in both if r["season"] >= 2021], "pre28"),
                  "per_season": by_season(both, "pre28")},
        "served_on_pre28_rows": {"all": cell(both), "six": cell([r for r in both if r["season"] >= 2021])}}
    res["pick_right"] = meta["pick"]

    # ---- per season and pooled
    per = by_season(rows)
    res["per_season"] = per
    res["pooled"] = {"rows_2013_26": cell(rows), "equal_season_2013_26": pooled_equal(per),
                     "rows_2021_26": cell(six),
                     "equal_season_2021_26": pooled_equal({s: c for s, c in per.items() if int(s) >= 2021})}
    cuts = {}
    cuts["week_band"] = cut(rows, lambda r: band(r["week"]), ["1-6", "7-12", "13+"])
    cuts["week_2026"] = {str(w): cell([r for r in rows if r["season"] == SEASON and r["week"] == w])
                         for w in sorted({r["week"] for r in rows if r["season"] == SEASON})}
    cuts["week_13plus_by_season"] = by_season([r for r in rows if r["week"] >= 13])
    cuts["home_away"] = cut(rows, lambda r: None if r.get("home") is None else ("home" if r["home"] else "away"))
    cuts["opp_qb_status"] = cut(rows, qb_status)
    q = np.quantile([r["served"] for r in rows], [0.25, 0.5, 0.75])
    cuts["our_number_quartile"] = cut(rows, lambda r: f"Q{1 + int(sum(r['served'] > x for x in q))}")
    cuts["our_number_quartile_edges"] = [float(x) for x in q]
    cuts["pa_tier_actual"] = cut(rows, lambda r: pa_tier(r.get("pa")),
                                 ["0", "1-6", "7-13", "14-20", "21-27", "28-34", "35+"])
    cuts["opp_implied_band"] = cut(rows, lambda r: oi_band(r.get("opp_implied")), ["<17", "17-20", "20-23", "23-26", "26+"])
    res["cuts"] = cuts

    # expected points allowed against the points allowed (the line's own miss, by season)
    pa = {}
    for s in sorted({r["season"] for r in rows}):
        rs = [r for r in rows if r["season"] == s and r.get("pa") is not None and r.get("opp_implied") is not None]
        if rs:
            e = np.array([r["pa"] - r["opp_implied"] for r in rs])
            pa[str(s)] = {"n": len(rs), "mean_pa": float(np.mean([r["pa"] for r in rs])),
                          "mean_opp_implied": float(np.mean([r["opp_implied"] for r in rs])),
                          "mean_pa_minus_implied": float(e.mean()), "se": float(e.std(ddof=1) / math.sqrt(len(rs)))}
    res["points_allowed_vs_implied"] = pa
    res["components"] = component_table(rows)
    res["mean_actual_by_season"] = {str(s): {"n": len(v), "mean_actual": float(np.mean([r["actual"] for r in v])),
                                             "median_actual": float(np.median([r["actual"] for r in v])),
                                             "mean_served": float(np.mean([r["served"] for r in v]))}
                                    for s in sorted({r["season"] for r in rows})
                                    for v in [[r for r in rows if r["season"] == s]]}

    # ---- how many cells were looked at, and the largest
    looked = []
    for name, c in (("pooled 2013-26", res["pooled"]["rows_2013_26"]), ("2021-26", res["pooled"]["rows_2021_26"])):
        looked.append((name, c))
    looked += [(f"season {s}", c) for s, c in per.items()]
    for cname in ("week_band", "home_away", "opp_qb_status", "our_number_quartile", "opp_implied_band"):
        for lab, v in cuts[cname].items():
            for scope in ("all", "six", "s2026"):
                looked.append((f"{cname} {lab} [{scope}]", v[scope]))
    looked += [(f"2026 week {w}", c) for w, c in cuts["week_2026"].items()]
    looked += [(f"weeks 13+ {s}", c) for s, c in cuts["week_13plus_by_season"].items()]
    zs = [(n, c) for n, c in looked if c.get("n") and c.get("z_sw") is not None]
    k = len(zs)
    from statistics import NormalDist
    bar = NormalDist().inv_cdf(1 - 0.025 / k)
    res["cells_looked_at"] = {
        "n": k, "bonferroni_z": bar, "expected_beyond_2_by_chance": k * 0.0455,
        "beyond_2": [{"cell": n, "n": c["n"], "share": c["share"], "z_sw": c["z_sw"], "thin": c["thin"]}
                     for n, c in sorted(zs, key=lambda x: -abs(x[1]["z_sw"])) if abs(c["z_sw"]) >= 2],
        "beyond_bonferroni": [n for n, c in zs if abs(c["z_sw"]) >= bar],
        "note": "the points-allowed tier of the actual game is not counted: it conditions on the result"}

    # ---- the ledger and the registered diagnostic
    try:
        res["ledger"] = ledger_part(rows)
    except Exception as e:
        res["ledger"] = {"error": f"{type(e).__name__}: {e}"}

    # ---- print
    print("\nSERVED DEF CONTROL, walk 2013-26 (scored - ours; share = scored above ours, ties half; z_sw clustered by season-week)")
    for s, c in per.items():
        pk = meta["pick"]["served"].get(s, {})
        print(line(s, c), f" pick-right close {f(pk.get('close_rate'))} ({pk.get('close_pairs')} pairs)")
    for n, c in (("rows 2013-26", res["pooled"]["rows_2013_26"]), ("rows 2021-26", res["pooled"]["rows_2021_26"])):
        print(line(n, c))
    for n in ("equal_season_2013_26", "equal_season_2021_26"):
        c = res["pooled"][n]
        print(f"{n:<34} n {c['n']:>5} share {f(c['share'])} z_sw {f(c['z_sw'], 2, True):>6} mean {f(c['mean_err'], 2, True)} "
              f"med {f(c['med_err'], 2, True)} MAE {f(c['mae'], 2)}")
    c = res["controls"]
    print(f"\ncontrols: served vs pre-28-Dec on {c['rows_also_pre28']} shared rows: {c['rows_differ_0.05']} differ 0.05+ "
          f"({c['share_differ_0.05']:.1%}), mean diff {c['mean_diff']:+.3f}")
    print(line("pre-28 control, its rows", c["pre28"]["all"]))
    print(line("served, same rows", c["served_on_pre28_rows"]["all"]))
    for cname in ("week_band", "home_away", "opp_qb_status", "our_number_quartile", "pa_tier_actual", "opp_implied_band"):
        print(f"\n{cname}")
        for lab, v in cuts[cname].items():
            print(line(f"  {lab} [2013-26]", v["all"]))
            print(line(f"  {lab} [2021-26]", v["six"]))
            print(line(f"  {lab} [2026]", v["s2026"]))
    print("\n2026 by week")
    for w, c in cuts["week_2026"].items():
        print(line(f"  week {w}", c))
    print("\nweeks 13+ by season")
    for s, c in cuts["week_13plus_by_season"].items():
        print(line(f"  {s}", c))
    print("\ncomponents (Sleeper stat lines, 2020 on; points per game on league settings)")
    for s, c in res["components"].items():
        if c.get("n"):
            print(f"  {s} n {c['n']:>4} total {c['total']:.2f} | " + " ".join(f"{g} {c['pts'][g]:+.2f}" for g in GROUPS)
                  + f" | sacks {c['cnt']['sack']:.2f} int {c['cnt']['int']:.2f} fr {c['cnt']['fum_rec']:.2f} "
                    f"td {c['cnt']['td']:.3f} pa {c['cnt']['pts_allow']:.1f} (lines = actual {c['lines_equal_actual']:.0%})")
    print("\npoints allowed against the line's implied")
    for s, c in pa.items():
        print(f"  {s} n {c['n']:>4} allowed {c['mean_pa']:.2f} implied {c['mean_opp_implied']:.2f} "
              f"diff {c['mean_pa_minus_implied']:+.2f} (se {c['se']:.2f})")
    k = res["cells_looked_at"]
    print(f"\ncells looked at {k['n']}; beyond 2 SE: {len(k['beyond_2'])} (chance alone: {k['expected_beyond_2_by_chance']:.1f}); "
          f"Bonferroni bar z {k['bonferroni_z']:.2f}: {k['beyond_bonferroni'] or 'none'}")
    for b in k["beyond_2"]:
        print(f"  {b['cell']:<44} n {b['n']:>5} share {b['share']:.3f} z_sw {b['z_sw']:+.2f}{'  thin' if b['thin'] else ''}")
    L = res["ledger"]
    if "error" in L:
        print("\nledger:", L["error"])
    else:
        print(f"\nLEDGER {L['ref']} weeks {L['weeks_held']} pending {L['pending']} {L['pending_weeks']}")
        for w, c in L["per_week"].items():
            if c.get("n"):
                print(f"  week {w} n {c['n']:>3} share {c['share']:.3f} z {c['z']:+.2f} mean {c['mean_err']:+.2f} "
                      f"MAE {c['mae']:.2f} {c['published_by']} {c['groups']}")
        c = L["season"]
        print(f"  season n {c['n']} share {c['share']:.3f} z {c['z']:+.2f} mean {c['mean_err']:+.2f} med {c['med_err']:+.2f} MAE {c['mae']:.2f}")
        c = L["season_to_week_16"]
        print(f"  to Week 16 n {c['n']} share {c['share']:.3f} z {c['z']:+.2f} mean {c['mean_err']:+.2f} med {c['med_err']:+.2f} MAE {c['mae']:.2f}")
        g = L["live_walk_gap"]
        print(f"  live_walk_gap n {g['n']}: published - walk mean {f(g['mean_gap'], 2, True)} median {f(g['median_gap'], 2, True)} "
              f"|gap| 0.25+ {f(g['share_abs_0.25'], 2)} 1.0+ {f(g['share_abs_1.0'], 2)}; coin published "
              f"{f(g['coin_published'].get('share'))} walk {f(g['coin_walk'].get('share'))}; actual equal {g['actual_equal']}")
        print("  input gaps (ledger - walk):", json.dumps({k2: {a: round(b, 3) for a, b in v.items()} for k2, v in g["input_gaps"].items()}))
        for e in g["examples"]:
            print("   ", json.dumps(e))
    if REPORT.exists():                # task 2's numbers (score.py) live under "score" in the same file: kept
        old = json.loads(REPORT.read_text())
        if "score" in old:
            res["score"] = old["score"]
    REPORT.write_text(json.dumps(res, indent=1, default=str) + "\n")
    print(f"\nwrote {REPORT.relative_to(ROOT)} ({time.time() - t:.0f}s)")
    if record and "error" not in res["ledger"]:
        import protocol as P
        g = dict(res["ledger"]["live_walk_gap"])
        g.pop("examples", None)
        g["ledger_ref"] = res["ledger"]["ref"]
        g["ledger_season_coin"] = res["ledger"]["season"]
        P.Registry(REGISTRY).record("def_calibration", "live_walk_gap", g)
        print("recorded def_calibration / live_walk_gap")
    return res


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "walk":
        walk()
    else:
        tables(record="--record" in sys.argv)
