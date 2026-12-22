"""RB with a key teammate out: why those backs run over our number, and one registered fix (offline; numpy).
reports/research_rb_mate_out.md. Owner, 18 Dec 2026: picked "RB with key mate out" from the Fable option card.

    PY scripts/research_rb_mate_out.py frame      # today's served RB numbers, rolling origin -> RM_OUT/frame.pkl
    PY scripts/research_rb_mate_out.py splits     # where the gap lives
    PY scripts/research_rb_mate_out.py cause      # which members read the absence, and how much of it they keep
    PY scripts/research_rb_mate_out.py register   # the one primary, before scoring
    PY scripts/research_rb_mate_out.py score      # protocol.verdict on the primary and the reported variants

Served numbers: the Blend's walk-forward series for RB (RM_WF: `git show origin/blend-train:wf/RB.json.gz`, fields
17) on the training matrix of the same build (RM_MAT/mat_RB.npz), rebuilt as a live build serves them: the rank member
behind own_model's 3-day gate, each week's median shift from earlier rows, the line / QB-change lean to the Base
model, the high-line lift (train_blend.hi_line_g, walk-forward) and triggered recency (blend_model.trigger_recent).
Row facts (om_mate_out, conditional shares) from the Base model's row cache of the same field version (RM_ROWS).
Nothing here is read by a build.
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import os
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import blend_model as BM  # noqa: E402
import train_blend as TB  # noqa: E402
from sources import ROOT  # noqa: E402

OUT = Path(os.environ.get("RM_OUT") or ROOT / ".cache" / "rbmate")
MAT = Path(os.environ.get("RM_MAT") or OUT / "mat")
WFD = Path(os.environ.get("RM_WF") or OUT / "wf")
ROWS = Path(os.environ.get("RM_ROWS") or OUT / "rows.json.gz")
IDS = Path(os.environ.get("RM_IDS") or OUT / "db_playerids.csv")
REG = ROOT / "reports" / "registry" / "research_rb_mate_out.jsonl"
T = list(range(2021, 2027))
POS = "RB"
XCOLS = ("a_mate_key_out", "a_mate_out_tsh", "a_mate_out_new_tsh", "a_mate_out_csh", "a_mate_out_new_csh",
         "a_mate_out_n", "a_mate_pos_out_sh", "a_mate_out_tsh_max", "a_mate_q_csh", "a_mate_q_tsh", "vacated",
         "p_carries_l4", "p_carries_s", "p_targets_l4", "p_targets_s", "p_games_s_n", "p_games_l4_n",
         "a_depth_ord", "a_depth_chg", BM.TRIG_RECENT, BM.TRIG_SEASON, "implied")
RCOLS = ("om_mate_out", "om_cond_n", "om_cond_dx", "om_lead", "om_csh", "om_csh_c", "om_tsh", "om_tsh_c", "om_xpts",
         "om_xpts_c", "om_g", "sleeper", "snap4", "committee", "depth_rank", "p_play", "om_ppg", "om_xcar",
         "om_xcar_c", "om_xtgt", "om_xtgt_c", "om_b_snap_jump", "recent", "vol", "om_newteam", "om_ret", "om_newqb",
         "om_qchg", "om_back", "om_miss")
MEMBERS = ("L2", "M1", "L3", "A4", "H5", "H1", "E3", "E6", "R3")


def cse(v, cl):
    u, inv = np.unique(cl, return_inverse=True)
    sums = np.bincount(inv, weights=v - v.mean())
    return math.sqrt(float((sums ** 2).sum())) / len(v) * math.sqrt(len(u) / max(len(u) - 1, 1))


def wmedian(x, w):
    o = np.argsort(x, kind="stable")
    c = np.cumsum(w[o])
    return float(x[o][np.searchsorted(c, 0.5 * c[-1])])


def frame(log=print):
    I = TB.Inputs(POS, root=MAT, wf_dir=WFD)
    M = I.M
    st = I.store()
    log(f"matrix rows {M.n}; walk-forward inputs {st.get('inputs')}")
    assert (st.get("inputs") or {}).get("fields") == TB.BM.champion_fields() if hasattr(BM, "champion_fields") else True
    n = M.n
    r3, alt, champ = I.wf("R3"), I.wf("E3"), I.wf("champ")
    fresh = I.fresh() & ~np.isnan(r3)
    u = np.where(fresh, r3, alt)
    order = M.season * 100 + M.week
    k = M.graded & np.isin(M.season, T) & ~np.isnan(u)
    # each week's median shift from the earlier rows of its own series (train_blend.shift_const)
    shift = np.zeros(n)
    for ser, sel in ((r3, fresh), (alt, ~fresh)):
        ks = M.graded & np.isin(M.season, T) & ~np.isnan(ser)
        for o in np.unique(order[k]):
            past = ks & (order < o)
            if past.sum() > TB.SHIFT_MIN:
                shift[(order == o) & sel] = float(np.median((M.y - ser)[past]))
    get = lambda c: (M.X[:, M.ci[c]].astype(float) if c in M.ci else np.full(n, np.nan))  # noqa: E731
    imp = get(BM.LEAN_COL)
    V, _ = I.legacy()
    val = lambda c: (get(c) if c in M.ci else (np.asarray(V[c], float) if c in V else  # noqa: E731
                                                (M.week.astype(float) if c == "week" else np.full(n, np.nan))))
    need = sorted(set(BM.TRIGGER_RECENT_COLS) | set(BM.QB_LEAN_COLS))
    cols = {c: val(c) for c in need}
    log("trigger columns missing: " + (", ".join(c for c in need if np.isnan(cols[c]).all()) or "none"))
    lw = np.zeros(n)
    fac = np.ones(n)
    trig = np.array([""] * n, dtype=object)
    for i in np.where(k)[0]:
        row = {c: (None if np.isnan(cols[c][i]) else float(cols[c][i])) for c in need}
        lw[i] = BM.lean_weight_for(None if np.isnan(imp[i]) else float(imp[i]), POS, row, ret=False)
        f, tg = BM.trigger_recent(row, POS)
        fac[i] = 1.0 if f is None else f
        trig[i] = ",".join(tg)
    raw = np.maximum(u + shift, 0.0)
    leaned = np.where(np.isnan(champ), raw, np.maximum((1 - lw) * raw + lw * np.nan_to_num(champ), 0.0))
    # the high-line lift, each week's g from the rows before it (the training job's own function)
    g = np.zeros(n)
    for o in np.unique(order[k]):
        s, w = int(o) // 100, int(o) % 100
        gg = TB.hi_line_g(I, s, w)["g"]
        g[(order == o) & (imp >= BM.HI_LINE_IMPLIED)] = gg
    lifted = leaned * (1 + g)
    served = np.maximum(lifted * fac, 0.0)
    A = dict(season=M.season, week=M.week, pid=M.pid, team=M.team, cluster=M.cluster, actual=M.y, k=k, raw=raw,
             leaned=leaned, lifted=lifted, served=served, champ=champ, fresh=fresh, lw=lw, hi_g=g, trig_f=fac,
             trig=trig, shift=shift, u=u)
    for c in MEMBERS:
        A[c] = I.wf(c)
    for c in XCOLS:
        A[c] = get(c)
    # the Base model's row facts, joined on season | week | gsis
    ids = {}
    with IDS.open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r["sleeper_id"] not in ("", "NA") and r["gsis_id"] not in ("", "NA"):
                ids[r["sleeper_id"]] = r["gsis_id"]
    got = json.loads(gzip.decompress(ROWS.read_bytes()))
    assert got["sig"].endswith(f"|{BM.champion_fields() if hasattr(BM, 'champion_fields') else 17}"), got["sig"][-6:]
    by = {}
    for r in got["rows"]:
        if r["pos"] == POS:
            by[(r["season"], r["week"], r.get("gsis") or ids.get(r.get("sleeper_id") or ""))] = r
    hit = [by.get((int(s), int(w), p)) for s, w, p in zip(M.season, M.week, M.pid)]
    A["joined"] = np.array([h is not None for h in hit])
    for c in RCOLS:
        A[c] = np.array([h[c] if (h is not None and isinstance(h.get(c), (int, float))) else np.nan for h in hit], float)
    A["name"] = np.array([(h or {}).get("name") or "" for h in hit])
    rank = np.full(n, 999)
    for o in np.unique(order[k]):
        i = np.where(k & (order == o))[0]
        rank[i[np.argsort(-served[i], kind="stable")]] = np.arange(1, len(i) + 1)
    A["rank"] = rank
    mae = lambda x: float(np.abs(M.y - x)[k].mean())  # noqa: E731
    log(f"RB rows {int(k.sum())}, joined to Base rows {int((k & A['joined']).sum())}, rank member {int((fresh & k).sum())}, "
        f"high-line rows {int((k & (g != 0)).sum())}, trigger rows {int((k & (fac != 1)).sum())}")
    log(f"MAE raw {mae(raw):.4f} leaned {mae(leaned):.4f} lifted {mae(lifted):.4f} served {mae(served):.4f} "
        f"Base {float(np.abs(M.y - champ)[k & ~np.isnan(champ)].mean()):.4f}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "frame.pkl").write_bytes(pickle.dumps(A))
    return A


def load():
    return pickle.loads((OUT / "frame.pkl").read_bytes())


def stat(A, m, col="served"):
    m = m & A["k"] & ~np.isnan(A[col])
    n = int(m.sum())
    if n < 30:
        return dict(n=n)
    d = (A["actual"] - A[col])[m]
    ab = (d > 0).astype(float) + 0.5 * (d == 0)
    base = (A["actual"] - A[col])[A["k"]].mean()
    return dict(n=n, above=100 * float(ab.mean()), z=float((ab.mean() - 0.5) / max(cse(ab, A["cluster"][m]), 1e-9)),
                miss=float(d.mean()), rel=float(d.mean() - base),
                zrel=float((d.mean() - base) / max(cse(d, A["cluster"][m]), 1e-9)),
                mae=float(np.abs(d).mean()), served=float(A[col][m].mean()))


def line(name, s):
    if s.get("n", 0) < 30:
        return f"| {name} | {s.get('n', 0)} | - | - | - | - |"
    return (f"| {name} | {s['n']} | {s['above']:.1f}% (z {s['z']:+.1f}) | {s['miss']:+.2f} | {s['rel']:+.2f} (z {s['zrel']:+.1f}) "
            f"| {s['served']:.1f} |")


def events(A):
    """Point-in-time event masks (the store's and the Base model's own flags)."""
    nz = lambda c: np.nan_to_num(A[c])  # noqa: E731
    om = nz("om_mate_out") > 0
    key = nz("a_mate_key_out") == 1.0
    csh, tsh = nz("a_mate_out_csh"), nz("a_mate_out_tsh")
    ncsh, ntsh = nz("a_mate_out_new_csh"), nz("a_mate_out_new_tsh")
    rb_mate = csh >= BM.TRIG_KEY_CSH          # a back with 40%+ of the carries is out
    rec_mate = (tsh >= BM.TRIG_KEY_TSH) & ~rb_mate
    new = ((ncsh >= BM.TRIG_KEY_CSH) | (ntsh >= BM.TRIG_KEY_TSH))      # the key usage is newly out: first game without
    old_c = (csh - ncsh) >= BM.TRIG_KEY_CSH
    old_t = (tsh - ntsh) >= BM.TRIG_KEY_TSH
    return dict(om=om, key=key, rb_mate=rb_mate, rec_mate=rec_mate, new=key & new & ~(old_c | old_t),
                later=key & (old_c | old_t), csh=csh, tsh=tsh, ncsh=ncsh, ntsh=ntsh)


def splits(log=print):
    A = load()
    E = events(A)
    top48, top24 = A["rank"] <= 48, A["rank"] <= 24
    lead = np.nan_to_num(A["om_lead"]) >= 0.5
    cn = np.nan_to_num(A["om_cond_n"])
    hdr = "| Rows | n | Above our number | Mean miss | v the position | Mean served |\n|---|---|---|---|---|---|"
    T1 = [("all RB", A["k"]), ("rosterable (top 48)", top48), ("starters class (top 24)", top24),
          ("Base flag om_mate_out, all", E["om"]), ("Base flag, top 48", E["om"] & top48),
          ("Base flag, top 24", E["om"] & top24),
          ("store flag a_mate_key_out, all", E["key"]), ("store flag, top 48", E["key"] & top48),
          ("store flag, top 24", E["key"] & top24),
          ("either flag, top 48", (E["om"] | E["key"]) & top48), ("neither flag, top 48", ~(E["om"] | E["key"]) & top48)]
    log("### 1. Re-measure\n\n" + hdr)
    for nm, m in T1:
        log(line(nm, stat(A, m)))
    ev = E["key"]
    T2 = [("the mate is a back (40%+ carries out)", ev & E["rb_mate"]),
          ("the mate is a receiver (20%+ targets out, no lead back out)", ev & E["rec_mate"]),
          ("first game without him (the key usage is newly out)", ev & E["new"]),
          ("later games (the key usage already missed the last game)", ev & E["later"]),
          ("back mate, first game", ev & E["rb_mate"] & E["new"]), ("back mate, later games", ev & E["rb_mate"] & E["later"]),
          ("receiver mate, first game", ev & E["rec_mate"] & E["new"]),
          ("receiver mate, later games", ev & E["rec_mate"] & E["later"]),
          ("no game of his own without them yet (om_cond_n 0)", ev & (cn == 0)),
          ("1-2 games without them", ev & (cn >= 1) & (cn <= 2)), ("3+ games without them", ev & (cn >= 3)),
          ("lead back", ev & lead), ("not the lead back", ev & ~lead),
          ("lead back, back mate out", ev & lead & E["rb_mate"]), ("not lead, back mate out", ev & ~lead & E["rb_mate"]),
          ("triggered recency fired (mate)", ev & np.array(["mate" in t for t in A["trig"]])),
          ("rank member served (fresh rank)", ev & A["fresh"]), ("rank-free recipe", ev & ~A["fresh"]),
          ("carry share out 40-60%", ev & (E["csh"] >= 0.4) & (E["csh"] < 0.6)), ("carry share out 60%+", ev & (E["csh"] >= 0.6))]
    for title, base in (("rosterable (top 48)", top48), ("starters class (top 24)", top24), ("every row", A["k"])):
        log(f"\n### 2. Where it lives: store flag, {title}\n\n" + hdr)
        for nm, m in T2:
            log(line(nm, stat(A, m & base)))
    log("\n### 3. By season (store flag, top 48) and by number\n\n" + hdr)
    for s in T:
        log(line(str(s), stat(A, ev & top48 & (A["season"] == s))))
    log("\n### 4. Same rows, each number (store flag, top 48; then back mate out, top 48)\n")
    log("| Number | Above (key mate out) | Mean miss | MAE | Above (back mate out) | Mean miss | MAE |\n|---|---|---|---|---|---|---|")
    for c in ("served", "lifted", "leaned", "raw", "champ", "L2", "M1", "L3", "A4", "H5", "E6", "sleeper"):
        a, b = stat(A, ev & top48, c), stat(A, ev & E["rb_mate"] & top48, c)
        if a.get("n", 0) >= 30 and b.get("n", 0) >= 30:
            log(f"| {c} | {a['above']:.1f}% (z {a['z']:+.1f}, n {a['n']}) | {a['miss']:+.2f} | {a['mae']:.3f} | "
                f"{b['above']:.1f}% (z {b['z']:+.1f}, n {b['n']}) | {b['miss']:+.2f} | {b['mae']:.3f} |")
    json.dump({nm: stat(A, m & top48) for nm, m in T2}, (OUT / "splits.json").open("w"), indent=1, default=float)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    fn = {"frame": frame, "splits": splits, "cause": cause, "register": register, "score": score}.get(cmd)
    if fn is None:
        sys.exit(__doc__)
    fn()


def cause(log=print):
    """Usage against the expectation by absence group, and which exported members read the absence."""
    import re
    A = load()
    E = events(A)
    M = TB.D.Mat(POS, MAT)
    car, tgt = M.part("y_car"), M.part("y_tgt")
    k = A["k"] & A["joined"] & ~np.isnan(car)
    cn = np.nan_to_num(A["om_cond_n"])
    lead = np.nan_to_num(A["om_lead"]) >= 0.5
    ev, rb = E["key"], E["key"] & E["rb_mate"]
    G = [("no key mate out", ~ev & ~E["om"]), ("receiver mate out", ev & E["rec_mate"]),
         ("back mate out, first game", rb & E["new"]),
         ("back mate out, later; no game of his own without them", rb & E["later"] & (cn == 0)),
         ("back mate out, later; 1-2 games of his own without them", rb & E["later"] & (cn >= 1) & (cn <= 2)),
         ("back mate out, later; 3+ games of his own without them", rb & E["later"] & (cn >= 3)),
         ("back mate out, lead back", rb & lead), ("back mate out, not the lead", rb & ~lead)]
    for title, base in (("rosterable (top 48)", A["rank"] <= 48), ("every row", np.ones(len(k), bool))):
        log(f"\n### Usage against the expectation, {title}\n")
        log("| Rows | n | Carries | Pro-rata expected | Conditional expected | Actual / conditional | Season a game | Targets "
            "| Conditional expected | Actual / conditional | Base above | Served above | Served miss v the position |")
        log("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for nm, m in G:
            m = m & k & base
            if m.sum() < 30:
                continue
            f = lambda x: float(np.nanmean(x[m]))  # noqa: E731
            sb, ss = stat(A, m, "champ"), stat(A, m)
            log(f"| {nm} | {int(m.sum())} | {f(car):.2f} | {f(A['om_xcar']):.2f} | {f(A['om_xcar_c']):.2f} | "
                f"{f(car) / f(A['om_xcar_c']):.2f} | {f(A['p_carries_s']):.2f} | {f(tgt):.2f} | {f(A['om_xtgt_c']):.2f} | "
                f"{f(tgt) / f(A['om_xtgt_c']):.2f} | {sb['above']:.1f}% (z {sb['z']:+.1f}) | {ss['above']:.1f}% (z {ss['z']:+.1f}) | "
                f"{ss['rel']:+.2f} (z {ss['zrel']:+.1f}) |")
    pat = re.compile(r"a_mate|vacat|om_.*_c$|om_.*_cq$|om_cond")
    log("\n### Do the members read the absence? (origin/blend-train export)\n")
    for mname in ("L2", "L3", "H5", "M1"):
        f = OUT / f"{mname}.json"
        if not f.exists():
            continue
        cols = [c if isinstance(c, str) else str(c[0]) for c in json.loads(f.read_text())["cols"]]
        log(f"- {mname}: {len(cols)} columns; absence columns: " + ", ".join(c for c in cols if pat.search(c)))
    f = OUT / "export_RB.json"
    if f.exists():
        r = json.loads(f.read_text())["recipes"]["this_week"]["ranked"]
        log(f"- stack members {r['members']}; weights by split {r['splits']} (off, on): "
            + json.dumps([[[round(x, 2) for x in w] for w in sp] for sp in r["weights"]]))


# ------------------------------------------------------------------------------------------------ the test
SOUND = ("A back whose team's 40%+ carry back is out takes work his season numbers do not show, and the models pass "
         "only part of it on: those rows score above the served number more often than half the time.")
FORM = ("RB, this week's row: served x (1 + g) after every other layer, on rows where {ev}; g = served-weighted median "
        "of scored/served - 1 on earlier event rows minus earlier other rows (rows served 1+; {n}+ rows each side, else "
        "0), clipped to +-0.3, refit each week on the rows before it. Targeted rows: top 48 with the event.")
IDEA = "RB with a key teammate out"
VARIANTS = {      # name: (event text, min rows, primary)
    "rb_back_out": ("a teammate back with 40%+ of the team's RB carries is out (a_mate_out_csh >= 0.40)", 100, True),
    "rb_om_flag": ("the Base model's om_mate_out flag is set (the gap hunt's form, on today's served number)", 100, False),
    "rb_key_out": ("the store's a_mate_key_out flag is set (20%+ targets or 40%+ carries out)", 100, False),
    "rb_back_out_first": ("that 40%+ of the carries is newly out (a_mate_out_new_csh >= 0.40: the first game without him)", 40, False),
    "rb_back_out_window": ("a 40%+ carry back is out and it is the first game without him or the row has 1-2 games of "
                           "its own without them (om_cond_n)", 60, False),
    "rb_back_out_lead": ("a 40%+ carry back is out and the row is the lead back among those playing (om_lead)", 100, False),
    "rb_rec_out": ("20%+ of the targets is out and no 40%+ carry back is (the control: no gap seen there)", 100, False),
}


def masks(A):
    E = events(A)
    cn = np.nan_to_num(A["om_cond_n"])
    lead = np.nan_to_num(A["om_lead"]) >= 0.5
    first = E["ncsh"] >= BM.TRIG_KEY_CSH
    return {"rb_back_out": E["rb_mate"], "rb_om_flag": E["om"], "rb_key_out": E["key"], "rb_back_out_first": first,
            "rb_back_out_window": E["rb_mate"] & (first | ((cn >= 1) & (cn <= 2))),
            "rb_back_out_lead": E["rb_mate"] & lead, "rb_rec_out": E["rec_mate"] & E["key"]}


def lift(A, ev, min_rows):
    """Walk-forward: (new number, {season*100+week: g})."""
    sv, y, k = A["served"], A["actual"], A["k"]
    order = A["season"] * 100 + A["week"]
    ratio = y / np.maximum(sv, 1.0) - 1.0
    out, par = sv.copy(), {}
    for o in np.unique(order[k]):
        ok = k & (order < o) & (sv >= 1.0)
        pe, po = ok & ev, ok & ~ev
        g = 0.0
        if pe.sum() >= min_rows and po.sum() >= min_rows:
            g = float(np.clip(wmedian(ratio[pe], sv[pe]) - wmedian(ratio[po], sv[po]), -0.3, 0.3))
        rows = k & (order == o) & ev
        out[rows] = np.maximum(sv[rows] * (1 + g), 0.0)
        par[int(o)] = round(g, 4)
    return out, par


def register():
    import protocol as P
    reg = P.Registry(REG)
    for name, (ev, n, primary) in VARIANTS.items():
        if reg.entry(IDEA, name) is None:
            reg.register(IDEA, name, FORM.format(ev=ev, n=n), primary=primary)
    print(P.registry_table(REG))


def score(log=print):
    import calibrate as C
    import protocol as P
    A = load()
    reg = P.Registry(REG)
    D = SimpleNamespace(actual=A["actual"], cluster=A["cluster"])
    MK = masks(A)
    k, a = A["k"], A["served"]
    nz = lambda c: np.nan_to_num(A[c])  # noqa: E731
    trig = lambda t: np.array([t in x.split(",") for x in A["trig"]])  # noqa: E731
    views = {"top 24": A["rank"] <= 24, "top 12": A["rank"] <= 12, "top 48": A["rank"] <= 48,
             "teammate out (Base flag)": nz("om_mate_out") > 0, "QB change": (nz("om_newqb") > 0) | (nz("om_qchg") > 0),
             "returner (0.5+ return points a game)": nz("om_ret") >= 0.5, "new team": nz("om_newteam") > 0,
             "back from 2+ missed": trig("return"), "lead back": nz("om_lead") >= 0.5, "not the lead": nz("om_lead") < 0.5}
    res = {}
    log("| Variant | Rows lifted | Pooled | W/T | 2021 .. 2026 % | 2026 | Targeted rows (top 48) | Above our number, targeted | "
        "Top 24 with the event | Above, top 24 | Latest g | Verdict |")
    log("|---|---|---|---|---|---|---|---|---|---|---|---|")
    detail = []
    for name, (_, n_min, primary) in VARIANTS.items():
        ev = MK[name]
        b, par = lift(A, ev, n_min)
        tgt = ev & (A["rank"] <= 48)
        t24 = ev & (A["rank"] <= 24)
        per = {s: C.compare(D, a, b, k & (A["season"] == s)) for s in T}
        per = {s: x for s, x in per.items() if x.get("n")}
        sub, s24 = C.compare(D, a, b, k & tgt), C.compare(D, a, b, k & t24)
        v = P.verdict(per, subset=sub, sound=SOUND)
        reg.record(IDEA, name, {"summary": f"RB {100 * (v['pooled']['pct'] or 0):+.3f}% z {v['pooled']['z']}; targeted "
                                           f"{100 * (sub.get('pct') or 0):+.2f}% z {sub.get('z')}"})
        v = P.verdict(per, subset=sub, sound=SOUND, registry_entry=reg.entry(IDEA, name))
        ab = lambda x, m: 100 * float(((A["actual"] - x)[k & m] > 0).mean())  # noqa: E731
        why = "" if v["adopt"] else " (not adopted: " + "; ".join(v["reasons"] or v["small_win"] or [str(v.get("registry"))]) + ")"
        log(f"| {name}{' (primary)' if primary else ''} | {int((k & ev).sum())} | {100 * (v['pooled']['pct'] or 0):+.3f}% "
            f"(z {v['pooled']['z']}) | {v['wins_or_ties']}/{len(per)} | "
            + " ".join(f"{100 * (x['pct'] or 0):+.2f}" for x in v["seasons"].values())
            + f" | z {v['seasons'][2026]['z']} | {100 * (sub.get('pct') or 0):+.2f}% (z {sub.get('z')}, n {sub.get('n')}) | "
            f"{ab(a, tgt):.1f}% -> {ab(b, tgt):.1f}% | {100 * (s24.get('pct') or 0):+.2f}% (z {s24.get('z')}, n {s24.get('n')}) | "
            f"{ab(a, t24):.1f}% -> {ab(b, t24):.1f}% | {par[max(par)]:+.3f} | {v['path'] or 'fail'}{why} |")
        vw = {nm: C.compare(D, a, b, k & m) for nm, m in views.items()}
        res[name] = dict(pooled=v["pooled"], seasons={s: [x["pct"], x["z"]] for s, x in v["seasons"].items()}, targeted=sub,
                         top24=s24, path=v["path"], adopt=v["adopt"], expected_realised=v["expected_realised"],
                         size=par[max(par)], sizes={o: g for o, g in par.items() if o % 100 in (1, 9, 15)},
                         above=[ab(a, tgt), ab(b, tgt)], views=vw)
        detail.append((name, vw, v))
    log("\n### Views (gain on the view's rows; every RB row in it, changed or not)\n")
    log("| Variant | " + " | ".join(views) + " | Expected realised |")
    log("|---|" + "---|" * (len(views) + 1))
    for name, vw, v in detail:
        log(f"| {name} | " + " | ".join(f"{100 * (x.get('pct') or 0):+.2f}% (z {x.get('z')})" for x in vw.values())
            + f" | {v['expected_realised']} |")
    (OUT / "score.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
