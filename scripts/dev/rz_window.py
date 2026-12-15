#!/usr/bin/env python3
"""rz_window.py: research for reports/research_rz_window.md (the red-zone window mean; offline, numpy for `walk`).

    python scripts/dev/rz_window.py side [2020-2026]   # both readings of rz and gl for every row, rebuilt from raw
    python scripts/dev/rz_window.py walk               # rolling origin 2021-26: the Base model on each reading
    python scripts/dev/rz_window.py weights            # the Base model's weight on rz and gl, and a drop-both walk

`side` runs matrix.week_rows on every week (rows rebuilt from the raw files, point-in-time) and records, for each
row, rz and gl read the old way (a game without a touch skipped) and the fixed way (a played game with published
play-by-play and no touch counts 0): .cache/rz_window_side.json, {"season|week|gsis": [rz_old, gl_old, rz_new,
gl_new, window games, games zero-filled, games with play-by-play, sleeper id, name, team, pos]}. `walk` puts each reading on the same graded rows (own_model_eval's
rows) and walks own_model week by week; the control (old against old) must score exactly 0."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sources import CACHE, ROOT, Fetcher  # noqa: E402

SIDE = CACHE / "rz_window_side.json"
OUT = ROOT / "reports" / "research_rz_window.json"


def side(seasons: str | None) -> None:
    import matrix as M
    cfg = json.loads((ROOT / "config.json").read_text())
    f = Fetcher()
    league = f.sleeper(f"/league/{cfg['league_id']}")
    U = M.Universe(f, int(league["season"]), league)
    M.use_numpy()
    real = M.touch_window_mean
    seen = {}

    def both(pbp, key, gsis, window, zero_fill=False):
        old, new = real(pbp, key, gsis, window, zero_fill=False), real(pbp, key, gsis, window, zero_fill=True)
        have = sum(1 for g in window if f"{gsis}|{g['week']}" in ((pbp.get(g["season"]) or {}).get(key) or {}))
        pub = sum(1 for g in window if M.pbp_published(pbp.get(g["season"]), g.get("team"), g["week"]))
        seen[(gsis, key)] = (old or 0.0, new or 0.0, len(window), pub - have, pub)
        return real(pbp, key, gsis, window, zero_fill)

    M.touch_window_mean = both
    out = json.loads(SIDE.read_text()) if SIDE.exists() else {}
    a, _, b = (seasons or f"{M.FIRST_SEASON}-{U.current}").partition("-")
    for s in range(int(a), int(b or a) + 1):
        last = 18 if s < U.current else max(int(g["week"]) for g in U.schedule if int(g["season"]) == s
                                             and M.kickoff_utc(g).timestamp() < time.time() - 4 * 3600)
        for w in range(2, last + 1):
            t = time.time()
            seen.clear()
            rows = M.week_rows(U, s, w)
            for r in rows:
                g = r.get("gsis")
                if g and (g, "rz") in seen:
                    rz, gl = seen[(g, "rz")], seen[(g, "gl")]
                    out[f"{s}|{w}|{g}"] = [rz[0], gl[0], rz[1], gl[1], rz[2], rz[3], rz[4], r.get("sleeper_id"),
                                           r.get("name"), r.get("team"), r.get("pos")]
            print(f"{s} W{w}: {len(rows)} rows ({time.time() - t:.0f}s)", flush=True)
            SIDE.write_text(json.dumps(out))

IDEA, PRIMARY = "rz_window", "zero_fill"
SOUND = ("a bug fix: red-zone and goal-line touches a game were averaged over only the games with a touch; "
         "a played game with published play-by-play and no touch is a true 0")
HEAVY_RZ = 3.0      # "red-zone heavy": the old reading at 3+ touches a game


def walk() -> None:
    import copy
    import numpy as np
    import calibrate as C
    import own_model as OM
    import own_model_eval as E
    import own_views as OV
    import protocol as P

    reg = P.Registry(ROOT / "reports" / "registry" / "rz_window_20261215.json")
    if reg.entry(IDEA, PRIMARY) is None:
        reg.register(IDEA, PRIMARY, "rz and gl over the role window with a played, published game without a touch "
                     "counted 0 (matrix.touch_window_mean zero_fill=True), replacing the skip; RB, WR, TE Base model",
                     primary=True)
        reg.register(IDEA, "control", "the old reading written through the same swap: must score exactly 0",
                     primary=False)
    side = json.loads(SIDE.read_text())
    by_sid, by_name = {}, {}
    for k, v in side.items():
        s, w, _ = k.split("|")
        by_sid[(int(s), int(w), k.split("|")[2])] = v
        if v[7]:
            by_sid[(int(s), int(w), "sid:" + str(v[7]))] = v
        by_name[(int(s), int(w), v[8], v[9])] = v
    rows = E.augmented_rows()

    def find(r):
        return (by_sid.get((r["season"], r["week"], r.get("gsis"))) if r.get("gsis") else None) \
            or (by_sid.get((r["season"], r["week"], "sid:" + str(r["sleeper_id"]))) if r.get("sleeper_id") else None) \
            or by_name.get((r["season"], r["week"], r.get("name"), r.get("team")))

    skill = [r for r in rows if r["pos"] in ("RB", "WR", "TE")]
    stats = {"rows": len(skill), "joined": 0, "old_matches_row": 0, "changed": 0, "unpublished_games": 0}
    swap_old, swap_new = [], []
    for r in rows:
        a, b = dict(r), dict(r)
        v = find(r) if r["pos"] in ("RB", "WR", "TE") else None
        if v:
            stats["joined"] += 1
            same = abs((r.get("rz") or 0) - v[0]) < 6e-4 and abs((r.get("gl") or 0) - v[1]) < 6e-4
            stats["old_matches_row"] += same
            stats["unpublished_games"] += v[4] - v[6]
            if same and (v[2] != v[0] or v[3] != v[1]):
                stats["changed"] += 1
                b["rz"], b["gl"] = round(v[2], 3), round(v[3], 3)
            a["rz"], a["gl"] = (round(v[0], 3), round(v[1], 3)) if same else (r.get("rz"), r.get("gl"))
        swap_old.append(a)
        swap_new.append(b)
    print(stats, flush=True)
    opp = C.opponents()
    pos3 = ("RB", "WR", "TE")
    preds = {}
    for name, rs in (("base", rows), ("control", swap_old), (PRIMARY, swap_new)):
        t = time.time()
        D = C.Data(rs, opp)
        preds[name] = E.walk(D, E.Cols(D), lambda p: OM.FEATURES[p], positions=pos3)
        print(f"{name} walked ({time.time() - t:.0f}s)", flush=True)
    D = C.Data(rows, opp)
    a, b = preds["base"], preds[PRIMARY]
    ctl = E.by_pos_season(D, a, preds["control"], positions=pos3)
    tab = E.by_pos_season(D, a, b, positions=pos3)
    print(E.fmt(ctl, "control"))
    print(E.fmt(tab, PRIMARY))
    changed = np.array([x.get("rz") != y.get("rz") or x.get("gl") != y.get("gl") for x, y in zip(rows, swap_new)])
    rz_old = np.array([float(r.get("rz") or 0) for r in rows])
    rz_new = np.array([float(r.get("rz") or 0) for r in swap_new])
    lvl = np.fmax(np.nan_to_num(D.base), np.nan_to_num(D.recent))
    ev = [OV.events(r) for r in rows]
    masks = {"changed rows (targeted)": changed, f"red-zone heavy (old rz >= {HEAVY_RZ:g})": rz_old >= HEAVY_RZ,
             "rz cut by half or more": changed & (rz_new <= 0.5 * rz_old), "starters (level 10+)": lvl >= 10,
             "unchanged rows": ~changed,
             **{f"event: {k}": np.array([e[k] for e in ev]) for k in ("qb_change", "teammate_out", "returner", "new_team")}}
    la, lb = [None if np.isnan(x) else float(x) for x in a], [None if np.isnan(x) else float(x) for x in b]
    cl = list(D.cluster)
    out = {"stats": stats, "control": ctl, "table": tab, "subsets": {}, "verdict": {}, "player_season": {}}
    for pos in pos3 + ("ALL",):
        pm = (D.pos == pos) if pos != "ALL" else np.isin(D.pos, pos3)
        gm = D.graded & np.isin(D.season, E.TARGETS) & pm
        out["subsets"][pos] = {}
        for label, m in masks.items():
            keep = gm & m
            ix = [i for i in range(len(rows)) if keep[i]]
            res = OV.subset_compare([rows[i] for i in ix], [la[i] for i in ix], [lb[i] for i in ix], lambda r: True,
                                    [cl[i] for i in ix])
            out["subsets"][pos][label] = res
            print(f"{pos:4s} {label:34s} n {res.get('n', 0):6d} gain {res.get('gain')} pct {res.get('pct')} z {res.get('z')}")
        if pos != "ALL":
            v = P.verdict(tab[pos]["seasons"], subset=out["subsets"][pos]["changed rows (targeted)"], sound=SOUND,
                          registry_entry=reg.entry(IDEA, PRIMARY))
            out["verdict"][pos] = v
            print(f"{pos}: adopt {v['adopt']} path {v['path']} two_se {v['two_se']} reasons {v['reasons']}", flush=True)
            items = [{"key": r.get("gsis") or r.get("sleeper_id") or r.get("name"), "season": r["season"], "week": r["week"], "pos": r["pos"], "name": r.get("name"),
                      "sleeper_id": r.get("sleeper_id"), "gsis": r.get("gsis"), "team": r.get("team"),
                      "actual": r["actual"], "old": la[i], "new": lb[i]}
                     for i, r in enumerate(rows) if gm[i] and la[i] is not None and lb[i] is not None]
            try:
                out["player_season"][pos] = OV.player_season_view(items, "old", "new")
            except Exception as e:  # noqa: BLE001
                out["player_season"][pos] = {"error": repr(e)}
            print(pos, "player-season", json.dumps(out["player_season"][pos], default=str)[:600])
    if reg.entry(IDEA, PRIMARY)["result"] is None:
        reg.record(IDEA, "control", {p: ctl[p]["pooled"] for p in ctl})
        reg.record(IDEA, PRIMARY, {p: {"pooled": tab[p]["pooled"], "adopt": out["verdict"].get(p, {}).get("adopt"),
                                       "path": out["verdict"].get(p, {}).get("path")} for p in tab})
    OUT.write_text(json.dumps(E._clean(out), indent=1, default=str))
    print(P.registry_table(reg.path))

def weights() -> None:
    """The Base model's weight on rz and gl, before and after the fix (fit on every row loaded, rank-free inputs),
    their points on 2026 rows, and a drop-both walk on the fixed rows. reports/research_rz_window_weights.json."""
    import numpy as np
    import calibrate as C
    import own_model as OM
    import own_model_eval as E

    side = json.loads(SIDE.read_text())
    by = {}
    for k, v in side.items():
        s, w, g = k.split("|")
        by[(int(s), int(w), g)] = v
        if v[7]:
            by[(int(s), int(w), "sid:" + str(v[7]))] = v
        by[(int(s), int(w), v[8], v[9])] = v
    rows = E.augmented_rows()
    old = []
    for r in rows:
        a = dict(r)
        v = (by.get((r["season"], r["week"], r.get("gsis"))) or by.get((r["season"], r["week"], "sid:" + str(r.get("sleeper_id"))))
             or by.get((r["season"], r["week"], r.get("name"), r.get("team")))) if r["pos"] in ("RB", "WR", "TE") else None
        if v:
            a["rz"], a["gl"] = round(v[0], 3), round(v[1], 3)
        old.append(a)
    opp = C.opponents()
    out = {}
    cur = max(r["season"] for r in rows)
    for label, rs in (("before", old), ("after", rows)):
        D = C.Data(rs, opp)
        cols = E.Cols(D)
        lvl = np.fmax(np.nan_to_num(D.base), np.nan_to_num(D.recent))
        for pos in ("RB", "WR", "TE"):
            names = list(OM.rank_free(pos))
            m = E.fit_np(D, cols, np.ones(D.n, bool), pos, cur, names, OM.RIDGE.get(pos, 1.0))
            sel = D.graded & (D.pos == pos) & (D.season == cur)
            X = cols.X(names, sel)
            contrib = (X - m["mu"]) / m["sd"] * m["beta"][1:]
            pred = E._ridge(cols, m, sel)
            top = np.zeros(sel.sum(), bool)
            wk, lv = D.week[sel], lvl[sel]
            for w in np.unique(wk):
                ix = np.where(wk == w)[0]
                top[ix[np.argsort(-lv[ix])[:12]]] = True
            start = lv >= 10
            tot = np.abs(contrib).sum(1)
            o = out.setdefault(pos, {})[label] = {"n_inputs": len(names), "rows_2026": int(sel.sum())}
            for n in ("rz", "gl"):
                j = names.index(n)
                c = contrib[:, j]
                rank = int((np.abs(m["beta"][1:]) > abs(m["beta"][j + 1])).sum()) + 1
                o[n] = {"pts_per_touch_a_game": round(float(m["beta"][j + 1] / m["sd"][j]), 4),
                        "std_beta": round(float(m["beta"][j + 1]), 4), "rank_of_abs_std_beta": rank,
                        "mean": round(float(m["mu"][j]), 3), "sd": round(float(m["sd"][j]), 3),
                        "mean_abs_pts_all": round(float(np.abs(c).mean()), 3),
                        "mean_abs_pts_starters": round(float(np.abs(c[start]).mean()), 3),
                        "mean_abs_pts_top12": round(float(np.abs(c[top]).mean()), 3),
                        "mean_pts_top12": round(float(c[top].mean()), 3),
                        "share_of_abs_contrib_top12": round(float((np.abs(c[top]) / tot[top]).mean()), 4)}
            both = contrib[:, names.index("rz")] + contrib[:, names.index("gl")]
            o["both"] = {"mean_abs_pts_starters": round(float(np.abs(both[start]).mean()), 3),
                         "mean_abs_pts_top12": round(float(np.abs(both[top]).mean()), 3),
                         "max_abs_pts": round(float(np.abs(both).max()), 3),
                         "top12_mean_projection": round(float(pred[top].mean()), 2),
                         "share_of_prediction_variance": round(float(np.var(both) / np.var(contrib.sum(1))), 4)}
            print(pos, label, json.dumps(o), flush=True)
    D = C.Data(rows, opp)
    cols = E.Cols(D)
    pos3 = ("RB", "WR", "TE")
    full = E.walk(D, cols, lambda p: OM.FEATURES[p], positions=pos3)
    drop = E.walk(D, cols, lambda p: [n for n in OM.FEATURES[p] if n not in ("rz", "gl")], positions=pos3)
    tab = E.by_pos_season(D, drop, full, positions=pos3)
    print(E.fmt(tab, "value of rz and gl together (fixed rows): without -> with"))
    out["drop_both"] = tab
    (ROOT / "reports" / "research_rz_window_weights.json").write_text(json.dumps(E._clean(out), indent=1, default=str))



if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "side":
        side(sys.argv[2] if len(sys.argv) > 2 else None)
    elif cmd == "walk":
        walk()
    elif cmd == "weights":
        weights()
    else:
        sys.exit(__doc__)
