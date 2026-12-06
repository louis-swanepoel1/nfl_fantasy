"""Rank gate test runner (offline; numpy, scipy from .cache/venv). Registry: rankgate/registry.json.

    .cache/venv/bin/python scripts/dev/bakeoff/rankgate/gate_run.py inputs RB TE    # scrape dates + rank columns per state
    .cache/venv/bin/python scripts/dev/bakeoff/rankgate/gate_run.py members RB TE   # R3m (control) and R3m_f, every state
    .cache/venv/bin/python scripts/dev/bakeoff/rankgate/gate_run.py stacks RB       # RB stack weights: G0 (control), G3, G4
    .cache/venv/bin/python scripts/dev/bakeoff/rankgate/gate_run.py score RB TE     # variants x states -> results.json
    .cache/venv/bin/python scripts/dev/bakeoff/rankgate/gate_run.py tables          # results.json -> tables.md

Reads .cache/bakeoff, .cache/bakeoff_ranks, .cache/champcheck and .cache/blend (read only); writes only
.cache/rankgate/. Every number for week w is fitted on rows before w. Files on disk are reused, so a stopped run
restarts where it was.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import time
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
BAKE = HERE.parent
ROOT = HERE.parents[3]
for p in (ROOT / "scripts", BAKE / "ranks", BAKE, HERE):
    sys.path.insert(0, str(p))
import data as D  # noqa: E402
import rule as G  # noqa: E402

OUT = ROOT / ".cache" / "rankgate"
BLEND = ROOT / ".cache" / "blend"
RANKS = ROOT / ".cache" / "bakeoff_ranks"
T = D.TARGETS
STATES = ("final", "midweek", "missed")          # rank-input sets; "thursday" = final on Thursday rows
BASE = {"RB": "E3", "TE": "E6"}
STACK_ROWS = 6000


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def mat(pos):
    import champcheck as C
    return C.team_game(D.Mat(pos))


def _iso(d):
    return "" if d is None else d.isoformat()


# ----------------------------------------------------------------------------------------------- inputs
def inputs(pos):
    """Per row: game date, weekday, week w-1's last game date, the Wednesday, and the scrape each state reads; the
    rank columns per state (final = the ranks test's own file; midweek and missed rebuilt here)."""
    f = OUT / f"inputs_{pos}.npz"
    if f.exists():
        return load_inputs(pos)
    import feats as F
    M = D.Mat(pos)
    src = F.source()
    wd = G.load_games(ROOT / ".cache" / "games.csv")
    gd = F.gamedays()
    days = [gd.get(str(g)) or "" for g in M.game]
    wed = {}
    for s in np.unique(M.season):
        for w in np.unique(M.week[M.season == s]):
            k = np.where((M.season == s) & (M.week == w))[0]
            wed[(int(s), int(w))] = G.wednesday([days[i] for i in k if days[i]])   # as wirein.wednesday_before
    dates = src.dates["wk"].get(pos) or []
    rec = {k: [] for k in ("gameday", "prev", "wed", "sc_final", "sc_midweek", "sc_missed")}
    rows_mid, rows_mis = [], []
    gi = M.ci["om_g"]
    for i in range(M.n):
        s, w = int(M.season[i]), int(M.week[i])
        g = days[i] or None
        pv = G.prev_last(wd, s, w)
        we = wed.get((s, w))
        rec["gameday"].append(g or "")
        rec["prev"].append(_iso(pv))
        rec["wed"].append(_iso(we))
        sc = {st: (G.state_scrape(st, dates, g, we, pv) if g else None) for st in ("final", "midweek", "missed")}
        for st, d in sc.items():
            rec["sc_" + st].append(_iso(d))
        games = 0.0 if np.isnan(M.X[i, gi]) else float(M.X[i, gi])
        # midweek: exactly wirein.midweek_ranks (before = min(game date, Wednesday))
        before = min(g, _iso(we)) if g and we else None
        r = F.row_features(src, str(M.pid[i]), pos, s, before, games)
        r["_k"] = (s, w, str(M.team[i]))
        rows_mid.append(r)
        # missed: read strictly before the game week's own scrape, within MAX_AGE of the game date
        if g and sc["final"] is not None and sc["missed"] != sc["final"]:
            r2 = F.row_features(src, str(M.pid[i]), pos, s, sc["final"].isoformat(), games)
            if sc["missed"] is None:     # the scrape before is over MAX_AGE days old at the game: no weekly rank
                r2.update({c: None for c in F.WK}, rk_wk_none=1.0)
        else:
            r2 = F.row_features(src, str(M.pid[i]), pos, s, g, games) if g else F.row_features(None, "", pos, s, None)
        r2["_k"] = r["_k"]
        rows_mis.append(r2)
    if pos == "RB":
        F.backfield(rows_mid, lambda r: r["_k"])
        F.backfield(rows_mis, lambda r: r["_k"])
    cols = F.columns(pos)
    Rm = np.array([[np.nan if r.get(c) is None else r[c] for c in cols] for r in rows_mid], float)
    Rx = np.array([[np.nan if r.get(c) is None else r[c] for c in cols] for r in rows_mis], float)
    Rf, cf = F.load(pos)
    assert cf == cols
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = OUT / f"inputs_{pos}.tmp.npz"
    np.savez_compressed(tmp, R_final=Rf, R_midweek=Rm, R_missed=Rx, cols=np.array(cols),
                        **{k: np.array(v) for k, v in rec.items()}, season=M.season, week=M.week, pid=M.pid)
    tmp.rename(f)
    # checks: the midweek columns equal wirein's cache; the final scrape is the one the final columns were read from
    chk = {}
    bm = BLEND / f"rk_mid_{pos}.npz"
    if bm.exists():
        z = np.load(bm)
        chk["midweek_vs_wirein_max_abs"] = float(np.nanmax(np.abs(np.nan_to_num(z["R"], nan=-99) - np.nan_to_num(Rm, nan=-99))))
    wk = cols.index("ecr_wk_l")
    chk["final_has_rank_eq_has_scrape"] = bool(np.array_equal(~np.isnan(Rf[:, wk]), np.array(rec["sc_final"]) != ""))
    chk["missed_eq_final_where_unchanged"] = float(np.nanmax(np.abs(np.nan_to_num(Rf, nan=-99) - np.nan_to_num(Rx, nan=-99))[
        np.array(rec["sc_final"]) == np.array(rec["sc_missed"])]))
    (OUT / f"inputs_check_{pos}.json").write_text(json.dumps(chk, indent=1))
    log(pos, "inputs", json.dumps(chk))
    return load_inputs(pos)


def load_inputs(pos):
    z = np.load(OUT / f"inputs_{pos}.npz")
    return {k: z[k] for k in z.files} | {"cols": [str(c) for c in z["cols"]]}


def _date_arr(a):
    return np.array([np.datetime64(x) if x else np.datetime64("NaT", "D") for x in a], dtype="datetime64[D]")


def gates(pos, I):
    """{state: {"has", "own_week", "age3", "age"}} per row (state = the rank inputs the build reads)."""
    gd, pv = _date_arr(I["gameday"]), _date_arr(I["prev"])
    out = {}
    for st in STATES:
        sc = _date_arr(I["sc_" + st])
        has_sc = ~np.isnat(sc)
        age = (gd - sc).astype("timedelta64[D]").astype(float)
        age[~has_sc] = np.nan
        own = has_sc & (np.isnat(pv) | (sc > pv))
        has = ~np.isnan(I["R_" + st][:, I["cols"].index("ecr_wk_l")])
        out[st] = {"has": has, "scrape": has_sc, "own_week": has & own, "age3": has & (age <= G.AGE_CUT), "age": age}
    return out


# ----------------------------------------------------------------------------------------------- members
def member(pos, M, I, name, train_mask):
    """R3m's form, refitted weekly on final-state ranks of training rows in train_mask; applied to every state's
    rank inputs. Saved to OUT/member_<name>_<pos>.npz."""
    f = OUT / f"member_{name}_{pos}.npz"
    if f.exists():
        z = np.load(f)
        return {st: z[st] for st in STATES}
    import engines as E
    import harness as H
    cols = I["cols"]
    X = {st: H.r3_basis(I["R_" + st], cols, pos, pos == "RB") for st in STATES}
    hf = ~np.isnan(X["final"][:, 0])
    out = {st: np.full(M.n, np.nan) for st in STATES}
    for s in T:
        for w in sorted(set(M.week[M.graded & (M.season == s)].tolist())):
            te = M.test(s, w)
            tr = M.before(s, w) & hf & train_mask
            wt = E.norm_w(D.ramp_weights(M.season[tr], M.week[tr], s))
            Pp = E.Prep(X["final"][tr], wt)
            m = E.lad(Pp.Z, M.y[tr], wt, [3.0], E.ridge(Pp.Z, M.y[tr], wt, [12.0]))[0]
            for st in STATES:
                ks = te & ~np.isnan(X[st][:, 0])
                if ks.any():
                    out[st][ks] = np.maximum(E.lin(m, Pp.apply(X[st][ks])), 0.0)
        log(name, pos, s)
    np.savez_compressed(f, **out)
    return out


def stored(name, pos, M):
    out = np.full(M.n, np.nan)
    for s in T:
        z = np.load(RANKS / name / f"{pos}_{s}.npz")
        out[z["idx"]] = z["pred"]
    return out


def members(pos):
    M = mat(pos)
    I = inputs(pos)
    gt = gates(pos, I)
    r3m = member(pos, M, I, "R3m", np.ones(M.n, bool))
    k = M.graded & np.isin(M.season, T)
    st = stored("R3m", pos, M)
    both = k & ~np.isnan(st)
    ctrl = {"R3m_refit_vs_stored_max_abs": float(np.max(np.abs(r3m["final"][both] - st[both]))),
            "R3m_rows_null_mismatch": int((np.isnan(r3m["final"][k]) != np.isnan(st[k])).sum())}
    member(pos, M, I, "R3m_f", gt["final"]["own_week"])
    (OUT / f"control_member_{pos}.json").write_text(json.dumps(ctrl, indent=1))
    log(pos, "member control", json.dumps(ctrl))


# ----------------------------------------------------------------------------------------------- series
def fam_cols(pos, M):
    """RB: {season: [champ] + the season's family picks}, as wirein.midweek; TE: [champ, L2, M1]."""
    import train_blend as TB
    Ii = TB.Inputs(pos)
    if pos == "RB":
        return {s: [M.champ] + [Ii.wf(n) for n in TB.picks(pos, s)] for s in T}, Ii
    return {s: [M.champ, Ii.wf("L2"), Ii.wf("M1")] for s in T}, Ii


def fill_of(M, fam):
    fill = np.full(M.n, np.nan)
    for s in T:
        k = M.season == s
        fill[k] = np.mean([c[k] for c in fam[s]], 0)
    return fill


def stack_weights(M, cols, splits, season):
    """post.stack's weights for every week of one season (wirein.stack_weights_by_week, one season only)."""
    import post as PO
    out = {}
    k = M.graded & np.isin(M.season, T)
    A_all = np.column_stack(cols)
    for (s, w), _rows in PO.by_week(M):
        if s != season:
            continue
        past = PO.order(M, k & M.before(s, w))[-STACK_ROWS:]
        ws = []
        for sp in splits:
            side = sp[past]
            pair = []
            for val in (True, False):
                kp = side == val
                pair.append(PO.lad_simplex(A_all[past][kp], M.y[past][kp]) if kp.sum() >= 300
                            else np.full(A_all.shape[1], 1.0 / A_all.shape[1]))
            ws.append(pair)
        out[(s, w)] = ws
    return out


def weights_file(name, s):
    return OUT / f"stackw_{name}_RB_{s}.json"


def load_weights(name, s):
    """A season's stack weights. G0's are the wire-in's own (.cache/blend, read only) when they exist."""
    f = weights_file(name, s)
    if name == "G0" and not f.exists() and (BLEND / f"stackw_RB_{s}.json").exists():
        f = BLEND / f"stackw_RB_{s}.json"
    if not f.exists():
        return None
    return {tuple(map(int, kk.split("|"))): [[np.array(a), np.array(b)] for a, b in v]
            for kk, v in json.loads(f.read_text()).items()}


def rb_cols(name, M, fam, s, r3, fill, bins=None):
    """The stack's columns for a season: G0/G3 [champ, fam, R3m filled]; G4 [champ, fam, R3m_fresh, R3m_stale]."""
    rf = np.where(np.isnan(r3), fill, r3)
    if name != "G4":
        return fam[s] + [rf]
    fresh = bins & ~np.isnan(r3)
    stale = ~bins & ~np.isnan(r3)
    return fam[s] + [np.where(fresh, r3, fill), np.where(stale, r3, fill)]


def stacks(pos="RB"):
    import wirein as W
    import train_blend as TB
    M = mat(pos)
    I = inputs(pos)
    gt = gates(pos, I)
    fam, Ii = fam_cols(pos, M)
    fill = fill_of(M, fam)
    sp = [Ii.split(n) for n in TB.SPLITS]
    r3m = member(pos, M, I, "R3m", np.ones(M.n, bool))
    r3f = member(pos, M, I, "R3m_f", gt["final"]["own_week"])
    src = {"G0": r3m["final"], "G3": r3f["final"], "G4": r3m["final"]}
    for name in ("G0", "G3", "G4"):
        for s in T:
            if load_weights(name, s) is not None:
                continue
            t = time.time()
            cols = rb_cols(name, M, fam, s, src[name], fill, gt["final"]["age3"])
            Wt = stack_weights(M, cols, sp, s)
            f = weights_file(name, s)
            f.parent.mkdir(parents=True, exist_ok=True)
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps({f"{a}|{b}": [[list(map(float, x)), list(map(float, y))] for x, y in v]
                                       for (a, b), v in Wt.items()}))
            tmp.rename(f)
            log("stack", name, s, f"{time.time() - t:.0f}s")
    # control: G0 rebuilt from its weights equals the stored R3
    st = stored("R3", pos, M)
    re = np.full(M.n, np.nan)
    for s in T:
        k = M.season == s
        re[k] = W.apply_stack(M, load_weights("G0", s), rb_cols("G0", M, fam, s, r3m["final"], fill), sp)[k]
    k = M.graded & np.isin(M.season, T)
    ctrl = {"R3_rebuilt_vs_stored_max_abs": float(np.nanmax(np.abs(re[k] - st[k])))}
    (OUT / "control_stack_RB.json").write_text(json.dumps(ctrl, indent=1))
    log("stack control", json.dumps(ctrl))


def main():
    cmd, pos = sys.argv[1], sys.argv[2:] or ["RB", "TE"]
    if cmd == "inputs":
        for p in pos:
            inputs(p)
    elif cmd == "members":
        for p in pos:
            members(p)
    elif cmd == "stacks":
        stacks("RB")
    elif cmd == "score":
        import score_gate as SG
        for p in pos:
            SG.score(p)
    elif cmd == "tables":
        import score_gate as SG
        SG.tables()


if __name__ == "__main__":
    main()
