#!/usr/bin/env python3
"""fs_store_report.py: the numbers behind reports/foundation_store.md (Phase 2 job 10). Reads the built store only
(`.cache/fstore`), never the facts, except `stale` (T9's second screen), which loads one season's facts.

    python3 scripts/dev/fs_store_report.py parts  [--out FILE]        per group and season: columns, rows, non-null
    python3 scripts/dev/fs_store_report.py screen [--out FILE]        per position, all seasons: usable columns,
                                                                       all-null, constant, exact duplicates; T9's
                                                                       first screen (rank correlation with y_pts)
    python3 scripts/dev/fs_store_report.py stale 2025 [--out FILE]    T9's second screen: each non-legacy feature
                                                                       rebuilt one week staler, rank correlation again
    python3 scripts/dev/fs_store_report.py t1 2025 [--weeks 1,2,10,18] [--groups a,b] [--out FILE]
    python3 scripts/dev/fs_store_report.py wr [--out FILE]            the worked example: matrix("WR", 2020-26, all)
    python3 scripts/dev/fs_store_report.py sources [--out FILE]       per source and season: records and weeks

Definitions (all seasons together, one position at a time, the columns `matrix(pos, ...)` would accept):
  all-null    no row of the position has a value;
  constant    one distinct non-null value (nulls aside);
  duplicate   the same value (null included) on every row as an earlier column (sorted by name); the later one is
              listed with the column it repeats.
  T9 rank correlation: Spearman (average ranks) of the column with y_pts on rows where both are present (rows whose
  player has a stat line: the label file's y_pts); a column with fewer than 200 such rows is not scored.
Standard library only."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import features_store as FS  # noqa: E402

SEASONS = list(range(2020, 2027))
POSITIONS = ("QB", "RB", "WR", "TE", "K", "DEF")
MIN_ROWS = 200


def _peak_gb():
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024 / 1024


# ---------------------------------------------------------------------------------------------- parts
def parts(root):
    man = FS.load_manifest(root)
    F = man["features"]
    out = []
    for p in sorted(Path(root).glob("*__*.jsonl.gz")):
        h = FS.read_header(p)
        g, t, s = h["group"], h["table"], h["season"]
        names = sorted(h["cov"])
        shares, w = 0.0, 0
        for n in names:
            pos = F.get(n, {}).get("positions", "all")
            for p_, v in h["cov"][n].items():
                if t != "pw" or pos == "all" or p_ in pos:
                    shares += v
                    w += 1
        out.append({"group": g, "table": t, "season": s, "rows": h["n"], "cols": len(names),
                    "nonnull": round(shares / w, 4) if w else None, "bytes": p.stat().st_size})
    first = defaultdict(lambda: None)
    late = defaultdict(list)
    for n, m in F.items():
        if m.get("table") not in FS.TABLES:
            continue
        fs = m.get("first_season")
        g = m["group"]
        if fs is not None and (first[g] is None or fs < first[g]):
            first[g] = fs
        if fs is None or fs > 2020:
            late[g].append([n, fs])
    return {"parts": out, "first": dict(first), "late": dict(late),
            "groups": {g: v.get("hash") for g, v in man["groups"].items()}}


# ---------------------------------------------------------------------------------------------- columns
def usable_cols(man, pos):
    """Every column matrix(pos, ...) accepts: usable pw columns applicable at pos, t_* (team), o_* (the opponent's
    d_*), g_*, and x_* formulas applicable at pos."""
    F, out = man["features"], []
    for n, m in sorted(F.items()):
        if not m.get("usable"):
            continue
        if m["positions"] != "all" and pos not in m["positions"]:
            continue
        t = m.get("table")
        if t == "pw" or t == "gm" or t == "x":
            out.append(n)
        elif t == "tw":
            out.append(n if n.startswith("t_") else "o_" + n[2:] if n.startswith("d_") else None)
    return [c for c in out if c]


def group_of(man, c):
    F = man["features"]
    m = F.get(c) or F.get("d_" + c[2:])
    return m["group"] if m else "?"


def labels(root):
    y = {}
    for s in SEASONS:
        ids, cols = FS.read_table("lb", s, ["y_pts", "y_played"], root)   # the grading filter (report 12, note 16)
        for se, wk, pid, v, pl in zip(ids.get("season", []), ids.get("week", []), ids.get("pid", []),
                                       cols.get("y_pts", []), cols.get("y_played", [])):
            if v is not None and pl == 1:
                y[(se, wk, pid)] = v
    return y


def ranks(xs):
    order = sorted(range(len(xs)), key=xs.__getitem__)
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def pearson(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    sab = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    saa = sum((x - ma) ** 2 for x in a)
    sbb = sum((y - mb) ** 2 for y in b)
    return sab / math.sqrt(saa * sbb) if saa > 0 and sbb > 0 else None


def spearman(x, y):
    """(rho, n) on pairs where both are present."""
    pr = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
    if len(pr) < MIN_ROWS:
        return None, len(pr)
    a, b = zip(*pr)
    return pearson(ranks(list(a)), ranks(list(b))), len(pr)


def screen(root):
    man = FS.load_manifest(root)
    y = labels(root)
    out = {}
    for pos in POSITIONS:
        t0 = time.time()
        cols = usable_cols(man, pos)
        M = FS.matrix(pos, SEASONS, cols, root=root, manifest=man)
        n = len(M["ids"]["pid"])
        keys = list(zip(M["ids"]["season"], M["ids"]["week"], M["ids"]["pid"]))
        yy = [y.get(k) for k in keys]
        allnull, const, dup, seen, rho = [], [], [], {}, {}
        for c in cols:
            v = M["X"][c]
            nn = [x for x in v if x is not None]
            if not nn:
                allnull.append(c)
            elif len(set(nn)) == 1:
                const.append([c, nn[0], len(nn)])
            h = hashlib.sha1(json.dumps(v, separators=(",", ":")).encode()).hexdigest()
            if h in seen:
                dup.append([c, seen[h]])
            else:
                seen[h] = c
            if nn and len(set(nn)) > 1:
                r, k = spearman(v, yy)
                rho[c] = [None if r is None else round(r, 4), k, round(len(nn) / n, 4)]
        leg = [abs(r[0]) for c, r in rho.items() if group_of(man, c) == "legacy" and r[0] is not None]
        best = max(leg) if leg else None
        flags = sorted([[c, r[0]] for c, r in rho.items() if r[0] is not None and best is not None
                        and group_of(man, c) != "legacy" and abs(r[0]) >= best + 0.05], key=lambda x: -abs(x[1]))
        out[pos] = {"rows": n, "labelled": sum(1 for v in yy if v is not None), "usable": len(cols),
                    "allnull": allnull, "const": const, "dup": dup, "best_legacy": best,
                    "best_legacy_col": max(((abs(r[0]), c) for c, r in rho.items()
                                            if group_of(man, c) == "legacy" and r[0] is not None), default=(0, None))[1],
                    "top": sorted([[c, r[0], r[1]] for c, r in rho.items() if r[0] is not None],
                                  key=lambda x: -abs(x[1]))[:15],
                    "t9_flags": flags, "rho": rho, "seconds": round(time.time() - t0, 1)}
        del M
        print(pos, n, len(cols), len(allnull), len(const), len(dup), "flags", len(flags), f"{time.time() - t0:.0f}s",
              f"peak {_peak_gb():.2f} GB", flush=True)
    return out


# ---------------------------------------------------------------------------------------------- T9 stale
def stale(season, root, groups=None):
    """Each non-legacy feature of `season`'s Week w rows (w >= 2) rebuilt from facts truncated as of Week w - 1's
    first kickoff (so the row sees one week less: last week's games and this week's pre-game records removed), joined
    as matrix() joins, then the rank correlation with y_pts against the stored (fresh) values on the same weeks."""
    import fs_build
    t0 = time.time()
    facts = fs_build.load([season], log=None)
    FS.discover()
    reg = FS.REGISTRY
    gs = [g for g in sorted(groups or reg.groups()) if g != "legacy"]
    R = FS._rows_by_week(reg, facts, season, None)
    first_ko = {}
    for r in R["gm"]:
        k = FS.canon_utc(r["kickoff_utc"])
        first_ko[r["week"]] = min(first_ko.get(r["week"], k), k)
    weeks = sorted({r["week"] for r in R["pw"]})
    stale_vals = {t: {} for t in FS.TABLES}
    for w in weeks:
        if w < 2 or w - 1 not in first_ko:
            continue
        alt = facts.truncated(season, w - 1, first_ko[w - 1])
        for t in FS.TABLES:
            idx = [i for i, r in enumerate(R[t]) if r["week"] == w]
            feats = [f for f in reg.by(table=t) if f.group in gs]
            if not idx or not feats:
                continue
            got = FS.compute(alt, feats, [R[t][i] for i in idx], t)
            for n, vals in got.items():
                col = stale_vals[t].setdefault(n, {})
                for i, v in zip(idx, vals):
                    col[i] = v
        del alt
        print(f"week {w} {time.time() - t0:.0f}s peak {_peak_gb():.2f} GB", flush=True)
    # fresh values from the store, same rows
    man = FS.load_manifest(root)
    y = labels(root)
    ids, pw = FS.read_table("pw", season, None, root, man)
    tids, tw = FS.read_table("tw", season, None, root, man)
    gids, gm = FS.read_table("gm", season, None, root, man)
    # the universe's row order equals the stored order (both sorted by key)
    assert [(r["season"], r["week"], r["pid"]) for r in R["pw"]] == list(zip(ids["season"], ids["week"], ids["pid"]))
    tw_i = {k: i for i, k in enumerate(zip(tids["season"], tids["week"], tids["team"]))}
    gm_i = {k: i for i, k in enumerate(gids["game_id"])}
    out = {}
    for pos in POSITIONS:
        sel = [i for i, p in enumerate(ids["pos"]) if p == pos and ids["week"][i] >= 2]
        yy = [y.get((ids["season"][i], ids["week"][i], ids["pid"][i])) for i in sel]
        res = {}
        for c in usable_cols(man, pos):
            if c.startswith("x_") or group_of(man, c) not in gs:
                continue
            stored, t, join = FS._resolve(c, man["features"])
            if t == "pw":
                fresh = [pw[stored][i] for i in sel]
                st = [stale_vals["pw"].get(stored, {}).get(i) for i in sel]
            elif t == "tw":
                jx = [tw_i.get((ids["season"][i], ids["week"][i], ids[join][i])) for i in sel]
                fresh = [None if j is None else tw[stored][j] for j in jx]
                st = [None if j is None else stale_vals["tw"].get(stored, {}).get(j) for j in jx]
            else:
                jx = [gm_i.get(ids["game_id"][i]) for i in sel]
                fresh = [None if j is None else gm[stored][j] for j in jx]
                st = [None if j is None else stale_vals["gm"].get(stored, {}).get(j) for j in jx]
            nnf = [v for v in fresh if v is not None]
            if not nnf or len(set(nnf)) < 2:
                continue
            rf, nf = spearman(fresh, yy)
            rs, ns = spearman(st, yy)
            res[c] = [None if rf is None else round(rf, 4), nf, None if rs is None else round(rs, 4), ns]
        out[pos] = res
    return {"season": season, "groups": gs, "seconds": round(time.time() - t0, 1), "peak_gb": round(_peak_gb(), 2),
            "res": out}


# ---------------------------------------------------------------------------------------------- T1
def t1(season, weeks, groups=None):
    import fs_build
    t0 = time.time()
    facts = fs_build.load([season], log=None)
    load_s = time.time() - t0
    FS.discover()
    gs = sorted(groups or FS.REGISTRY.groups())
    out = {"season": season, "weeks": weeks, "load_s": round(load_s, 1), "groups": {}}
    for g in gs:
        t = time.time()
        bad = FS.truncation_check(facts, seasons=[season], weeks=weeks, groups=[g])
        out["groups"][g] = {"bad": bad, "seconds": round(time.time() - t, 1)}
        print(g, "clean" if not bad else bad, f"{time.time() - t:.0f}s peak {_peak_gb():.2f} GB", flush=True)
    out["peak_gb"] = round(_peak_gb(), 2)
    return out


# ---------------------------------------------------------------------------------------------- source weeks
def sources():
    """Per source and season: records and the weeks present (first, last, distinct), and what each fact module
    reported absent, from one complete facts load of 2020-26 (history included)."""
    import fs_build
    import fs_facts as FF
    t0 = time.time()
    tm = {}
    facts = fs_build.load(SEASONS, log=None, timings=tm)
    out = {"load": {k: round(v, 1) for k, v in tm.items()}, "absent": facts.fs_absent,
           "missing": getattr(facts, "fs_missing", None), "seasons": {}}
    every = sorted({r.get("season", r["known"][0]) for src in facts.sources() for r in facts.rows(src)
                    if isinstance(r.get("season", r["known"][0]), int)})
    for s in every:
        out["seasons"][s] = {k: v for k, v in FF.summary(facts, s).items() if v["rows"]}
    # games short: per source holding game ids, the played games (results) of 2019+ it lacks, by season and week
    played = defaultdict(set)
    for r in facts.rows("results"):
        if r.get("game_id") and r.get("season", 0) >= 2019:
            played[(r["season"], r["week"])].add(r["game_id"])
    short = {}
    for src in facts.sources():
        have = defaultdict(set)
        for r in facts.rows(src):
            g = r.get("game_id")
            if g and r.get("season") is not None and r.get("week") is not None:
                have[(r["season"], r["week"])].add(g)
        if not have:
            continue
        seasons_had = {k[0] for k in have}
        miss = {}
        for (se, wk), gs in sorted(played.items()):
            if se not in seasons_had:
                continue
            lack = sorted(gs - have.get((se, wk), set()))
            if lack:
                miss[f"{se}-{wk}"] = lack
        short[src] = miss
    out["games_short"] = short
    out["seconds"] = round(time.time() - t0, 1)
    out["peak_gb"] = round(_peak_gb(), 2)
    return out


# ---------------------------------------------------------------------------------------------- WR example
def wr(root):
    man = FS.load_manifest(root)
    cols = usable_cols(man, "WR")
    t0 = time.time()
    M = FS.matrix("WR", SEASONS, cols, root=root, manifest=man)
    t1_ = time.time() - t0
    n = len(M["ids"]["pid"])
    t0 = time.time()
    M2 = FS.matrix("WR", SEASONS, cols, impute="fold_mean", train=lambda r: r["season"] < 2026, root=root,
                   manifest=man)
    t2 = time.time() - t0
    return {"rows": n, "cols": len(cols), "out_cols_fold_mean": len(M2["cols"]), "seconds_none": round(t1_, 1),
            "seconds_fold_mean": round(t2, 1), "peak_gb": round(_peak_gb(), 2)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("parts", "screen", "stale", "t1", "wr", "sources"))
    ap.add_argument("season", nargs="?", type=int, default=2025)
    ap.add_argument("--weeks", default="1,2,10,18")
    ap.add_argument("--groups", default="")
    ap.add_argument("--root", default=str(FS.STORE))
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    gs = [g for g in a.groups.split(",") if g] or None
    if a.cmd == "parts":
        res = parts(a.root)
    elif a.cmd == "screen":
        res = screen(a.root)
    elif a.cmd == "stale":
        res = stale(a.season, a.root, gs)
    elif a.cmd == "t1":
        res = t1(a.season, [int(w) for w in a.weeks.split(",")], gs)
    elif a.cmd == "sources":
        res = sources()
    else:
        res = wr(a.root)
    text = json.dumps(res, indent=1, default=str)
    if a.out:
        Path(a.out).write_text(text)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
