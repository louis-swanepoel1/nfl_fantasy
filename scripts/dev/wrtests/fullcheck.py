#!/usr/bin/env python3
"""fullcheck.py: the full check of WR's starter weighting (reports/research_wr_fit_tests.md, "Full check"; registry
research_wr_fit_tests.jsonl, idea wr_starter_weight_full). Offline, numpy.

    fullcheck.py rebuild MAT_DIR WF_SRC_DIR OUT_DIR WEIGHT [--weeks N]   # WEIGHT 0 = the switch off (the control)
    fullcheck.py frames  MAT_DIR OFF_DIR ON2_DIR ON15_DIR OUT    # OUT/frame_{off,w2,w15}.npz
    fullcheck.py score   OUT [--record]                          # OUT holds the frames and off/, w2/, w15/
    fullcheck.py replay  MAT_DIR OUT SEASON WEEK EXPORT_DIR      # the latest built week, off against on

rebuild: OUT_DIR/WR.json.gz is WF_SRC_DIR's file with, week by week in order (2021-26), L2 refitted by the training
job's weekly fit (train_blend.fit_l2: the switch read from blend_model, patched here) and scored by the live scorer
(blend_model.score_linear on train_blend.hist_rows), E4 = the unranked recipe on the new L2, and the rank member's
series (R3m, R3 at the weight learned on the numbers so far: wrrank/backfill.week_series). M1 and the champion are
not touched. Nothing is written outside OUT_DIR. The control's largest change against the source file is printed.

score: the served number of each rebuilt file, made the same way (see `served`), compared row by row."""
import gzip
import json
import os
import shutil
import sys
import time
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402

import common as C  # noqa: E402  (sets the path)
sys.path[:0] = [str(C.SCRIPTS / "dev" / "bakeoff" / "ranks"), str(C.SCRIPTS / "dev" / "wrrank"),
                str(C.SCRIPTS / "dev" / "trigrec"), str(C.SCRIPTS / "dev" / "blendfix2"),
                str(C.SCRIPTS / "dev" / "bakeoff" / "lines"), str(C.SCRIPTS / "dev" / "bakeoff" / "audit"),
                str(C.SCRIPTS / "dev")]
import blend_model as BM  # noqa: E402
import train_blend as TB  # noqa: E402

POS = "WR"


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def switch(weight):
    if weight:
        BM.STARTER_W_POS, BM.STARTER_W = (POS,), float(weight)
    else:
        BM.STARTER_W_POS = ()


def l2_numbers(I, member, idx):
    """The live scorer's L2 number for matrix rows idx (Blend.member_numbers' recipe for a linear member)."""
    der = BM.DERIVED_X.get(POS) or {}
    cols = [c[0] for c in member["cols"]]
    out = []
    for row in TB.hist_rows(I, idx):
        vals = BM._f32([BM.derived_value(row, POS, c) if c in der else BM._num(row.get(c)) for c in cols])
        out.append(float(BM.score_linear(member, dict(zip(cols, vals)), None)))
    return out


def rebuild(mat, src, dest, weight, weeks=None):
    import backfill as BF
    switch(weight)
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy(Path(src) / f"{POS}.json.gz", dest / f"{POS}.json.gz")
    I = TB.Inputs(POS, mat, dest)
    st = I.store()
    orig = {n: dict(st["series"].get(n, {})) for n in ("L2", "E4", "R3m", "R3")}
    tag = BM.input_tag(POS)
    st["inputs"] = tag
    order = sorted(tuple(int(x) for x in k.split("|")) for k in st["weeks"])
    order = [k for k in order if k[0] in TB.TARGETS]
    for k in order:                     # every week is refitted below; the tags say how
        st["weeks"][f"{k[0]}|{k[1]}"]["inputs"] = tag
    I._store, I._wf = st, {}
    prob = BM.wf_input_problem(st, POS)
    if prob:
        raise SystemExit(prob)
    M = I.M
    worst = {n: 0.0 for n in orig}
    done = 0
    for s, w in order[:weeks] if weeks else order:
        idx = np.where(M.test(s, w))[0]
        if not len(idx):
            continue
        t0 = time.time()
        member = TB.fit_l2(I, s, w)
        m1 = I.wf("M1")
        new = l2_numbers(I, member, idx)
        st = I.store()
        for i, v in zip(idx, new):
            key = TB.wf_key(s, w, M.pid[i])
            if key not in orig["L2"]:
                continue                # the file holds no number for this row (extend skipped it): leave it
            st["series"]["L2"][key] = v
            if key in st["series"]["E4"] and not np.isnan(m1[i]):
                st["series"]["E4"][key] = BM.apply_spec({"kind": "mean", "members": ["L2", "M1"], "shift": 0.0},
                                                        {"L2": v, "M1": float(m1[i])}, None)
        I._store, I._wf = st, {}
        ser, wt = BF.week_series(I, s, w)
        st = I.store()
        for n in BF.NAMES:
            for i in idx:
                st["series"].get(n, {}).pop(TB.wf_key(s, w, M.pid[i]), None)
            st["series"].setdefault(n, {}).update(ser[n])
        st["weeks"][f"{s}|{w}"]["rank_weight"] = wt
        I._store, I._wf = st, {}
        for n in orig:
            for i in idx:
                key = TB.wf_key(s, w, M.pid[i])
                a, b = orig[n].get(key), st["series"][n].get(key)
                if (a is None) != (b is None):
                    worst[n] = float("inf")
                elif a is not None:
                    worst[n] = max(worst[n], abs(a - b))
        done += 1
        if w in (2, 10) or (s, w) == order[-1] or done <= 2:
            log(POS, s, w, f"{time.time() - t0:.1f}s", "rank weight", wt["w"], "largest change so far",
                {n: round(v, 6) for n, v in worst.items()})
        if w >= 17 or (s, w) == order[-1]:
            TB._write_store(I, st)
            I._store, I._wf = st, {}
    TB._write_store(I, st)
    log("done", done, "weeks; weight", weight, "largest change against the source file", worst, I.wf_file())


# ------------------------------------------------------------------------------------------------- the served number
def served(mat, wf_dir, weight):
    """The frame of one rebuilt file: graded target-season rows with an E4 number, served as this week's row is
    today: the recipe's walk-forward shift (constant, or the level table at LEVEL_SHIFT_POS), the rank recipe on a
    fresh rank, the line / QB-change leans toward the champion, then triggered recency."""
    import importlib.util
    sp = importlib.util.spec_from_file_location("trigrec_score", C.SCRIPTS / "dev" / "trigrec" / "score.py")
    TR = importlib.util.module_from_spec(sp)      # scripts/dev/trigrec/score.py: row_dicts, base_served
    sp.loader.exec_module(TR)
    switch(weight)
    I = TB.Inputs(POS, mat, wf_dir)
    prob = BM.wf_input_problem(I.store(), POS)
    assert prob is None, prob
    M = I.M
    e4, r3, r3m, l2, champ = (I.wf(n) for n in ("E4", "R3", "R3m", "L2", "champ"))
    ok = M.graded & np.isin(M.season, TB.TARGETS) & ~np.isnan(e4)
    ranked = ok & ~np.isnan(r3m) & I.fresh() & ~np.isnan(r3)
    raw = np.full(M.n, np.nan)
    for s, w in sorted(set(zip(M.season[ok].tolist(), M.week[ok].tolist()))):
        rec = TB.recipes(I, s, w)["this_week"]
        for i in np.where(ok & (M.season == s) & (M.week == w))[0]:
            spec, u = (rec["ranked"], r3[i]) if ranked[i] else (rec["unranked"], e4[i])
            raw[i] = max(float(u) + BM.spec_shift(spec, float(u), POS), 0.0)
    rows = TR.row_dicts(M)
    ret = not (POS in BM.RANK_RET_POS)
    out = TR.base_served(POS, M, raw, champ, rows, ret)
    trig = np.zeros(M.n, bool)
    for i in np.where(ok)[0]:
        f, _ = BM.trigger_recent(rows[i], POS)
        if f is not None:
            out[i], trig[i] = max(out[i] * f, 0.0), True
    leg = list(M.legacy)
    g = lambda c: (M.L[:, leg.index(c)].astype(float) if c in leg else np.full(M.n, np.nan))  # noqa: E731
    k = ok
    import own_views as OV
    evc = ("om_newqb", "om_qchg", "qb_good_delta", "om_mate_out", "om_back", "om_newteam")
    evv = {c: g(c) for c in evc}
    ev = [OV.events({c: (None if np.isnan(evv[c][i]) else float(evv[c][i])) for c in evc}) for i in np.where(k)[0]]
    extra = {"ev_" + e: np.array([x[e] for x in ev], bool) for e in OV.EVENTS}
    return {**extra, "key": np.array([TB.wf_key(a, b, c) for a, b, c in zip(M.season[k], M.week[k], M.pid[k])]),
            "season": M.season[k], "week": M.week[k], "team": M.team[k], "pid": M.pid[k], "y": M.y[k],
            "served": out[k], "raw": raw[k], "l2": l2[k], "e4": e4[k], "champ": champ[k], "ranked": ranked[k],
            "trig": trig[k], "qb": np.array([bool(BM.qb_change(rows[i])) for i in np.where(k)[0]]),
            "ret": np.nan_to_num(g("om_ret")[k]), "new_ramp": np.nan_to_num(g("om_b_new_ramp")[k]),
            "mate": np.nan_to_num(g("a_mate_key_out")[k]), "implied": g("implied")[k]}


def frames(mat, dirs, out):
    for name, (d, wt) in dirs.items():
        A = served(mat, d, wt)
        np.savez(Path(out) / f"frame_{name}.npz", **A)
        log(name, "rows", len(A["y"]), "ranked", int(A["ranked"].sum()), "triggered", int(A["trig"].sum()),
            "MAE served", round(float(np.abs(A["served"] - A["y"]).mean()), 4), "L2", round(float(np.nanmean(np.abs(A["l2"] - A["y"]))), 4))


# ------------------------------------------------------------------------------------------------- the scores
def score(out, record):
    import wscore as W
    import own_views as OV
    WS, G = W.WS, W.G
    F = {n: dict(np.load(Path(out) / f"frame_{n}.npz", allow_pickle=True)) for n in ("off", "w2", "w15")}
    A = F["off"]
    for n in ("w2", "w15"):
        assert list(F[n]["key"]) == list(A["key"]) and np.array_equal(F[n]["y"], A["y"]), n
        assert np.array_equal(F[n]["trig"], A["trig"])
    cl = np.array([f"{s}-{w}-{t}" for s, w, t in zip(A["season"], A["week"], A["team"])])
    a = A["served"]
    top = G.rank_in_week(A, a) <= 24
    print(f"rows {len(a)}; rank recipe served {int(A['ranked'].sum())}; triggered {int(A['trig'].sum())}; top 24 rows {int(top.sum())}")
    c0 = WS.compare(A["y"], a, a.copy(), A["season"], cl)
    print(f"control against itself: {c0['pct']:.1e} (MAE {c0['mae_a']:.4f})")
    res = []
    print("\n### Error\n\n" + W.HEAD)
    for n, var in (("w2", "full_w2"), ("w15", "full_w1.5")):
        b = F[n]["served"]
        W.line(f"{var}: served", A, a, b, cl, top, C.FULL_IDEA, var, W.SOUND_W, record, res)
        W.line(f"  {var}: before the leans and triggers", A, A["raw"], F[n]["raw"], cl, top, C.FULL_IDEA, var, W.SOUND_W, False, [])
        W.line(f"  {var}: the member alone (L2, weekly refits)", A, A["l2"], F[n]["l2"], cl, top, C.FULL_IDEA, var, W.SOUND_W, False, [])
    print("\n### Views (served; + = better)\n\n| Rows | n | full_w2 | 2026 | full_w1.5 | 2026 |\n|---|---|---|---|---|---|")
    views = [("Top 12 of the week", G.rank_in_week(A, a) <= 12), ("Top 24", top), ("25-36", (G.rank_in_week(A, a) > 24) & (G.rank_in_week(A, a) <= 36)),
             ("37 and lower", G.rank_in_week(A, a) > 36), ("Rank recipe served (fresh rank)", A["ranked"]), ("No fresh rank", ~A["ranked"]),
             ("Triggered recency rows", A["trig"]), ("Any lean (line or QB change)", np.abs(a - np.where(A["trig"], a, A["raw"])) > 1e-9)]
    views += [(f"Event: {e.replace('_', ' ')}", A["ev_" + e]) for e in OV.EVENTS]
    for name, m in views:
        cells = []
        for n in ("w2", "w15"):
            c = WS.compare(A["y"], a, F[n]["served"], A["season"], cl, m)
            s26 = None if c is None else c["seasons"].get(2026)
            cells += [WS.cell(c), "n/a" if not s26 else f"{100 * s26[0]:+.2f}% (z {s26[1]:+.1f})"]
        print(f"| {name} | {int(m.sum())} | " + " | ".join(cells) + " |")
    print("\n### Bias: share of rows scoring above the number, and mean move\n\n| Rows | off | 2x | 1.5x | mean move 2x | mean move 1.5x |\n|---|---|---|---|---|---|")
    coin = lambda v, m: 100 * float((((A["y"] - v) > 0) + 0.5 * ((A["y"] - v) == 0))[m].mean())  # noqa: E731
    for name, m in (("All", np.ones(len(a), bool)), ("Top 24", top), ("Top 24, 2026", top & (A["season"] == 2026)), ("Top 12", views[0][1])):
        print(f"| {name} | {coin(a, m):.1f}% | {coin(F['w2']['served'], m):.1f}% | {coin(F['w15']['served'], m):.1f}% | "
              f"{(F['w2']['served'] - a)[m].mean():+.3f} | {(F['w15']['served'] - a)[m].mean():+.3f} |")
    print("\n### Player-season view (own_views: top and bottom 10% of season residuals, 8+ games)\n")
    items = [{"key": str(p), "season": int(s), "week": int(w), "actual": float(y), "off": float(x), "w2": float(u), "w15": float(v)}
             for p, s, w, y, x, u, v in zip(A["pid"], A["season"], A["week"], A["y"], a, F["w2"]["served"], F["w15"]["served"])]
    for n in ("w2", "w15"):
        v = OV.player_season_view(items, "off", n)
        for g in ("over", "under"):
            x = v[g]
            print(f"- {n}, {g} ({x['off']['n']} of {v['player_seasons']} player-seasons): late-season miss {x['off']['late_abs']} -> {x[n]['late_abs']} "
                  f"(gain {x['late_gain']}, z {x['late_z']}); games until the miss halves {x['off']['halves_median']} -> {x[n]['halves_median']}, "
                  f"never {x['off']['never_halves']} -> {x[n]['never_halves']}")
    print("\n### Pick-right (higher number scored more; before -> after, z clustered by week, pairs)\n\n"
          "| Change | Top 24, every pair | Top 36, every pair | Top 36, within 3 points | All WRs, within 3 points | 2026: top 24 | 2026: top 36 | 2026: top 36 within 3 | 2026: all within 3 |\n|---|---|---|---|---|---|---|---|---|")
    for name, x, b in res:
        p, q = W.pick_cells(A, x, b), W.pick_cells(A, x, b, 2026)
        print(f"| {name} | {p[0]} | {p[1]} | {p[2]} | {p[3]} | {q[0]} | {q[1]} | {q[2]} | {q[3]} |", flush=True)
    print("\n### The rank member's weight and the shifts, as refitted\n")
    for n in ("off", "w2", "w15"):
        st = json.loads(gzip.decompress((Path(out) / n / "WR.json.gz").read_bytes()))
        wk = st["weeks"]
        print(n, "rank weight", {k: wk[k]["rank_weight"]["w"] for k in ("2021|17", "2023|17", "2024|17", "2025|10", "2026|2", "2026|14") if k in wk},
              "a,b at 2026|14", wk["2026|14"]["rank_weight"]["a"], wk["2026|14"]["rank_weight"]["b"])


# ------------------------------------------------------------------------------------------------- the live replay
def replay(mat, out, s, w, published):
    """Week (s, w)'s live WR rows (the build's saved state: .cache/blend_facts_<s>_<w>.pkl, its champion numbers and
    the Base rows, as scripts/dev/mccgap/case15.py reads them) scored by the export the training job would write
    from each rebuilt file: the published export with L2 and the recipes refitted (train_blend.fit_l2, recipes),
    every other member its own. Served as the live build serves this week's row (blend_live.finish)."""
    import pickle
    import blend_live as BL
    import fs_live as L
    st = pickle.load(open(C.ROOT / ".cache" / f"blend_facts_{s}_{w}.pkl", "rb"))
    rows = BL._kinds_from(st["prev"], L.registry(), kinds=("this",))["this"][POS]
    copy = json.load(open(C.ROOT / ".cache" / f"blend_live_{s}_{w}.json"))["this"]
    base = {str(r.get("sleeper_id")): r for r in json.load(open(C.ROOT / ".cache" / f"matrix_rows_{s}_{w:02d}.json"))
            if r.get("pos") == POS}
    names = {k: (r.get("name"), r.get("team")) for k, r in base.items()}
    for r in rows:
        BM.derive([r], POS)

    def run(model):
        o, l2, rec = {}, {}, {}
        for r in rows:
            sid = str(r.get("sleeper_id"))
            if sid not in copy or sid not in base or copy[sid]["m"].get("champ") is None:
                continue
            m, cm = model.member_numbers(r, (copy[sid]["m"]["champ"], None), True)
            f = BL.finish(model, m, cm, {c: r.get(c) for c in BL.ROW_KEEP}, "this")
            o[sid], l2[sid], rec[sid] = f["median"], m.get("L2"), f.get("recipe")
        return o, l2, rec

    res = {}
    switch(0)
    res["published"], _, recs = run(BM.load(BM._read(published), build=None))
    print("recipes served:", {k: sum(1 for v in recs.values() if v == k) for k in set(recs.values())})
    for n, wt in (("off", 0), ("w2", 2.0), ("w15", 1.5)):
        switch(wt)
        I = TB.Inputs(POS, mat, Path(out) / n)
        exp = json.loads(json.dumps(BM._read(published)))
        exp["members"]["L2"] = TB.fit_l2(I, s, w)
        exp["recipes"] = TB.recipes(I, s, w)
        res[n], res[n + "_l2"], _ = run(BM.load(exp, build=None))
        rw = exp["recipes"]["this_week"]["ranked"]
        log(n, "rows", len(res[n]), "rank weight", rw["rank_weight"]["w"], "shift E4", round(exp["recipes"]["later"]["shift"], 4),
            "R3", round(rw["shift"], 4), "table", [[round(x, 2), round(y, 2)] for x, y in exp["recipes"]["this_week"]["unranked"].get("shift_table") or []])
    ok = [p for p in res["off"] if res["off"][p] is not None and res["w2"][p] is not None]
    d0 = max(abs(res["off"][p] - res["published"][p]) for p in ok if res["published"][p] is not None)
    print(f"\n### Replay, {s} Week {w}: {len(ok)} WR rows; off against the published export: largest difference {d0:.4f}")
    order = sorted(ok, key=lambda p: -res["off"][p])
    rank = {p: i + 1 for i, p in enumerate(order)}
    for n in ("w2", "w15"):
        d = np.array([res[n][p] - res["off"][p] for p in order])
        new = sorted(ok, key=lambda p: -res[n][p])
        print(f"{n}: mean move {d.mean():+.3f}, mean |move| {np.abs(d).mean():.3f}, largest {np.abs(d).max():.2f}; top 12 {d[:12].mean():+.3f}, 13-24 {d[12:24].mean():+.3f}, "
              f"25-36 {d[24:36].mean():+.3f}, 37+ {d[36:].mean():+.3f}; top-24 membership changes {len(set(order[:24]) ^ set(new[:24])) // 2}, "
              f"top-36 {len(set(order[:36]) ^ set(new[:36])) // 2}; order changes inside the top 36: {sum(1 for i, p in enumerate(new[:36]) if order[i] != p)}")
    print("\n| WR | Team | Off (rank) | 2x | Move | 1.5x | Move |\n|---|---|---|---|---|---|---|")
    for p in sorted(ok, key=lambda p: -abs(res["w2"][p] - res["off"][p]))[:10]:
        nm, tm = names.get(p, (p, ""))
        print(f"| {nm} | {tm} | {res['off'][p]:.1f} ({rank[p]}) | {res['w2'][p]:.1f} | {res['w2'][p] - res['off'][p]:+.2f} | {res['w15'][p]:.1f} | {res['w15'][p] - res['off'][p]:+.2f} |")
    print("\nTop 10 movers among the top 36:\n\n| WR | Team | Off (rank) | 2x | Move | 1.5x | Move |\n|---|---|---|---|---|---|---|")
    for p in sorted(order[:36], key=lambda p: -abs(res["w2"][p] - res["off"][p]))[:10]:
        nm, tm = names.get(p, (p, ""))
        print(f"| {nm} | {tm} | {res['off'][p]:.1f} ({rank[p]}) | {res['w2'][p]:.1f} | {res['w2'][p] - res['off'][p]:+.2f} | {res['w15'][p]:.1f} | {res['w15'][p] - res['off'][p]:+.2f} |")


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if a[0] == "rebuild":
        n = int(sys.argv[sys.argv.index("--weeks") + 1]) if "--weeks" in sys.argv else None
        rebuild(a[1], a[2], a[3], float(a[4]), n)
    elif a[0] == "frames":
        frames(a[1], {"off": (a[2], 0), "w2": (a[3], 2.0), "w15": (a[4], 1.5)}, a[5])
    elif a[0] == "score":
        score(a[1], "--record" in sys.argv)
    elif a[0] == "replay":
        replay(a[1], a[2], int(a[3]), int(a[4]), a[5])
