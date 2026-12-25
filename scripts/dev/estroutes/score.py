"""I2: the route-share jump scored as pre-registered (offline; numpy). reports/research_est_routes_i2.md.
Registry reports/registry/est_routes.jsonl, idea route_share_jump, primary om_b_rte_jump_add.

    PY scripts/dev/estroutes/score.py prep            # columns, the control walk, the re-walked control (must be 0)
    PY scripts/dev/estroutes/score.py walk NAME       # one variant's walk, cached (.cache/estroutes/i2/)
    PY scripts/dev/estroutes/score.py served          # the served_layer diagnostic's frame and numbers
    PY scripts/dev/estroutes/score.py report          # every table, the verdicts, the registry result lines

Scored in own_model with own_model_exp's Runner (run / slice unchanged; the control is walked for RB/WR/TE only).
Nothing live is read or written; reports/own_model_exp.json is never touched.
"""
from __future__ import annotations

import gzip
import io
import json
import os
import subprocess
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(HERE)]

import calibrate as C  # noqa: E402
import est  # noqa: E402
import jump as J  # noqa: E402
import own_model as OM  # noqa: E402
import own_model_eval as E  # noqa: E402
import own_model_exp as X  # noqa: E402
import own_views as V  # noqa: E402
import pairwise  # noqa: E402
import protocol as P  # noqa: E402
from stats import paired_diff  # noqa: E402

CACHE = ROOT / ".cache"
WORK = CACHE / "estroutes" / "i2"
REG = ROOT / "reports" / "registry" / "est_routes.jsonl"
OUT_JSON = ROOT / "reports" / "research_est_routes_i2.json"
IDEA, PRIMARY = "route_share_jump", "om_b_rte_jump_add"
SOUND = "a receiver's routes are his opportunity; a one-game step is a role change the 75/25 target share reads slowly"
F = J.FIELD
WT = ("WR", "TE")
SEASONS = E.TARGETS
CLOSE = 1.0
# name -> (added inputs, positions, override columns {field: cols.npz key})
VARIANTS = {
    "control_rewalk": ([], WT, {}),
    PRIMARY: ([F], WT, {F: "rte"}),
    "snap_jump_add": (["om_b_snap_jump"], WT, {}),
    "rte_and_snap_jump_add": ([F, "om_b_snap_jump"], WT, {F: "rte"}),
    "real_route_jump_add": ([F], WT, {F: "real"}),
    "rte_jump_add_rb": ([F], ("RB",), {F: "rte"}),
}


def log(*a):
    print(*a, flush=True)


def runner() -> X.Runner:
    """own_model_exp.Runner without its all-position control walk: the control is walked for RB/WR/TE and cached."""
    R = X.Runner.__new__(X.Runner)
    R.registry, R.primaries, R.idea, R.log, R.results = None, {}, IDEA, log, {}
    R.rows = E.augmented_rows(log)
    R.D = C.Data(R.rows, C.opponents())
    R.cols = E.Cols(R.D)
    WORK.mkdir(parents=True, exist_ok=True)
    p = WORK / "base.npy"
    if p.exists():
        R.base = np.load(p)
    else:
        R.base = E.walk(R.D, R.cols, lambda pos: OM.FEATURES[pos], positions=X.SKILL)
        np.save(p, R.base)
    assert len(R.base) == R.D.n
    return R


def gsis_of(R):
    ids = E.sleeper_to_gsis()
    return [r.get("gsis") or ids.get(r.get("sleeper_id") or "") for r in R.rows]


def kickoff_days():
    import csv
    out = {}
    with (CACHE / "games.csv").open(newline="") as fh:
        for g in csv.DictReader(fh):
            if g["game_type"] == "REG":
                for t in (g["home_team"], g["away_team"]):
                    out[(int(g["season"]), J._t(t), int(g["week"]))] = g["gameday"]
    return out


def real_pack():
    aggs = est.load_aggs()
    return {str(s): a["truth"] for s, a in aggs.items() if a.get("truth")}


def build_cols(R) -> dict:
    p = WORK / "cols.npz"
    if p.exists():
        z = np.load(p)
        return {k: z[k] for k in z.files}
    hist = E.history_from_cache()
    gs = gsis_of(R)
    sh_e, sh_r, sh_s = J.shares(est.load()), J.shares(real_pack()), J.snap_shares(hist)
    charts = J.depth_charts(CACHE, range(2020, 2027), kickoff_days())
    n = R.D.n
    out = {k: np.zeros(n) for k in ("rte", "real", "snap", "depth")}
    for i, r in enumerate(R.rows):
        if r["pos"] not in X.SKILL:
            continue
        g = gs[i]
        out["rte"][i] = J.field(hist, sh_e, g, r)
        out["real"][i] = J.field(hist, sh_r, g, r) if r["season"] <= 2025 else 0.0
        out["snap"][i] = J.field(hist, sh_s, g, r)
        out["depth"][i] = 1.0 if J.depth_changed(charts, hist, g, r) else 0.0
    np.savez(p, **out)
    return out


def get_pred(R, name, cols):
    """The variant's predictions through Runner.run (cached)."""
    p = WORK / f"pred_{name}.npy"
    if p.exists():
        return np.load(p)
    extra, positions, ov = VARIANTS[name]
    pred, _ = R.run(name, X.add(extra, positions=positions) if extra else None,
                    override={f: cols[k] for f, k in ov.items()} or None, positions=positions)
    np.save(p, pred)
    return pred


# ---------------------------------------------------------------------------
def tab(R, pred, positions, mask=None, seasons=SEASONS):
    t = E.by_pos_season(R.D, R.base, pred, positions=positions, mask=mask)
    out = {}
    for p in positions:
        per = {Y: d for Y, d in t[p]["seasons"].items() if Y in seasons}
        out[p] = {"seasons": per, "pooled": P.pooled(per)}
    return out


def brief(d):
    return {k: d.get(k) for k in ("n", "gain", "se", "z", "pct", "mae_a", "mae_b")}


def pos_result(t):
    return {p: {"pooled": brief(d["pooled"]), "seasons": {int(Y): brief(x) for Y, x in d["seasons"].items()},
                "won_or_tied": sum(1 for x in d["seasons"].values() if P.wins_or_ties(x))} for p, d in t.items()}


def pick_right(R, pred, pos, seasons=SEASONS, close=CLOSE, draws=2000):
    """Close pairs (same position and week, control numbers within `close`): control and candidate hit rates on
    the same pairs (pairwise.hit_rate), the difference with a bootstrap SE over weeks; every pair beside it."""
    D = R.D
    m = D.graded & np.isin(D.season, seasons) & (D.pos == pos) & ~np.isnan(R.base) & ~np.isnan(pred)
    by = {}
    for i in np.where(m)[0]:
        by.setdefault((int(D.season[i]), int(D.week[i])), []).append((0, float(R.base[i]), float(D.actual[i]), float(pred[i])))
    wk = []
    for k in sorted(by):
        h = pairwise.hit_rate(by[k], close=close, other=True)
        cp, ap = h["close_pairs"], h["pairs"]
        wk.append((k[0], cp, (h["close_hit"] or 0) * cp, (h["close_other_hit"] or 0) * cp,
                   ap, (h["hit"] or 0) * ap, (h["other_hit"] or 0) * ap))
    A = np.array(wk, float)

    def rates(a):
        cp, ap = a[:, 1].sum(), a[:, 4].sum()
        return (a[:, 2].sum() / cp if cp else np.nan, a[:, 3].sum() / cp if cp else np.nan,
                a[:, 5].sum() / ap if ap else np.nan, a[:, 6].sum() / ap if ap else np.nan)
    rng = np.random.default_rng(20261225)
    c0, c1, a0, a1 = rates(A)
    bs = []
    for _ in range(draws):
        b = rates(A[rng.integers(0, len(A), len(A))])
        bs.append((b[1] - b[0], b[3] - b[2]))
    bs = np.array(bs)
    se_c, se_a = float(np.nanstd(bs[:, 0])), float(np.nanstd(bs[:, 1]))
    out = {"close_pairs": int(A[:, 1].sum()), "close_control": round(c0, 5), "close_candidate": round(c1, 5),
           "close_diff": round(c1 - c0, 5), "close_se": round(se_c, 5), "close_z": round((c1 - c0) / se_c, 2) if se_c else None,
           "pairs": int(A[:, 4].sum()), "all_control": round(a0, 5), "all_candidate": round(a1, 5),
           "all_diff": round(a1 - a0, 5), "all_se": round(se_a, 5), "all_z": round((a1 - a0) / se_a, 2) if se_a else None,
           "seasons": {}}
    for Y in seasons:
        a = A[A[:, 0] == Y]
        if len(a):
            r = rates(a)
            out["seasons"][int(Y)] = {"close_pairs": int(a[:, 1].sum()), "close_control": round(r[0], 4),
                                      "close_candidate": round(r[1], 4), "close_diff": round(r[1] - r[0], 4)}
    return out


def views(R, pred, gs, positions=WT):
    D = R.D
    ev = {}
    flags = [V.events(r) for r in R.rows]
    for name in V.EVENTS:
        mk = np.array([f[name] for f in flags], bool)
        ev[name] = {}
        for p in positions:
            m = D.graded & np.isin(D.season, SEASONS) & mk & (D.pos == p)
            ev[name][p] = brief(C.compare(D, R.base, pred, m))
    ps = {}
    for p in positions:
        m = D.graded & np.isin(D.season, SEASONS) & (D.pos == p) & ~np.isnan(R.base) & ~np.isnan(pred)
        items = [{"key": gs[i] or R.rows[i].get("sleeper_id"), "name": R.rows[i].get("name"), "season": int(D.season[i]),
                  "week": int(D.week[i]), "actual": float(D.actual[i]), "control": float(R.base[i]),
                  "variant": float(pred[i])} for i in np.where(m)[0]]
        v = V.player_season_view(items, "control", "variant")
        ps[p] = {"player_seasons": v["player_seasons"],
                 **{s: {"late_gain": v[s]["late_gain"], "late_se": v[s]["late_se"], "late_z": v[s]["late_z"],
                        "control": v[s]["control"], "variant": v[s]["variant"]} for s in ("over", "under")}}
    return ev, ps


# ---------------------------------------------------------------------------
# served_layer: the served Blend number + b x jump (b by least absolute error on earlier weeks)
# ---------------------------------------------------------------------------
BASE_SERIES = {"WR": "E4", "TE": "E6"}
SHIFT_MIN = 300      # scripts/dev/mccgap/gap.py: the walk-forward median shift needs this many earlier rows
B_MIN = 300          # earlier rows with a non-zero jump before b is fitted (else b = 0); stated, not tuned


def wmedian(x, w):
    o = np.argsort(x)
    c = np.cumsum(w[o])
    return float(x[o][np.searchsorted(c, 0.5 * c[-1])])


def served_frame(pos, R, gs, cols):
    """The served number as scripts/dev/mccgap/gap.py rebuilds it (origin/blend-train's walk-forward file, read
    only; the lean as scripts/dev/trigrec/score.py: no return lean where the rank member reads om_ret)."""
    import blend_model as BM
    raw = subprocess.run(["git", "-C", str(ROOT), "show", f"origin/blend-train:wf/{pos}.json.gz"],
                         capture_output=True, check=True).stdout
    S = json.load(gzip.open(io.BytesIO(raw)))["series"]
    bs = S[BASE_SERIES[pos]]
    D = R.D
    hr = {}
    for i, r in enumerate(R.rows):
        if r["pos"] == pos and gs[i]:
            hr[(r["season"], r["week"], gs[i])] = i
    recs = []
    for s in SEASONS:
        for w in range(2, 19):
            f = CACHE / f"matrix_rows_{s}_{w:02d}.json"
            if not f.exists():
                continue
            for r in json.load(f.open()):
                if r.get("pos") != pos or r.get("actual") is None or not r.get("played"):
                    continue
                k = f"{s}|{w}|{r.get('gsis')}"
                i = hr.get((s, w, r.get("gsis")))
                if k not in bs or i is None:
                    continue
                o = R.rows[i]
                rr = {**{a: b for a, b in o.items() if a.startswith(("om_", "qb_", "q_"))}, **r} if r.get("om_tsh") is None else r
                recs.append((s, w, k, float(r["actual"]), bs[k], S["R3"].get(k, np.nan), S["champ"].get(k, np.nan),
                             BM.lean_weight_for(r.get("implied"), pos, rr, ret=pos not in BM.RANK_RET_POS),
                             cols["rte"][i], str(D.cluster[i])))
    recs.sort(key=lambda r: r[:3])
    A = {n: np.array([r[j] for r in recs]) for j, n in enumerate(("season", "week", "key", "y", "base", "r3", "champ", "lw", "jump", "cl"))}
    sw = A["season"] * 100 + A["week"]
    use = ~np.isnan(A["r3"]) & (np.abs(A["r3"] - A["base"]) > 1e-12)
    r3 = np.where(np.isnan(A["r3"]), A["base"], A["r3"])
    sh_b, sh_r = np.zeros(len(sw)), np.zeros(len(sw))
    order = sorted(set(sw.tolist()))
    for q in order:
        te, tr = sw == q, sw < q
        if tr.sum() > SHIFT_MIN:
            sh_b[te] = np.median((A["y"] - A["base"])[tr])
            sh_r[te] = np.median((A["y"] - r3)[tr])
    rawn = np.where(use, np.maximum(A["r3"] + sh_r, 0.0), np.maximum(A["base"] + sh_b, 0.0))
    served = np.where(np.isnan(A["champ"]), rawn, np.maximum((1 - A["lw"]) * rawn + A["lw"] * A["champ"], 0.0))
    b = np.zeros(len(sw))
    nz = A["jump"] != 0
    for q in order:
        tr = (sw < q) & nz
        if tr.sum() >= B_MIN:
            b[sw == q] = wmedian((A["y"] - served)[tr] / A["jump"][tr], np.abs(A["jump"][tr]))
    cand = np.maximum(served + b * A["jump"], 0.0)
    A.update(served=served, cand=cand, b=b, rank_served=use)
    return A


def served_compare(A, mask=None):
    per = {}
    for Y in SEASONS:
        m = A["season"] == Y
        if mask is not None:
            m &= mask
        if not m.any():
            continue
        d = paired_diff((A["served"][m] - A["y"][m]).tolist(), (A["cand"][m] - A["y"][m]).tolist(), A["cl"][m].tolist())
        per[Y] = {"n": d["n"], "mae_a": round(d["loss_a"], 4), "mae_b": round(d["loss_b"], 4), "gain": round(d["mean"], 4),
                  "se": None if d["se"] is None else round(d["se"], 4), "z": None if d["z"] is None else round(d["z"], 2),
                  "pct": round(d["mean"] / d["loss_a"], 4) if d["loss_a"] else None}
    return {"seasons": per, "pooled": P.pooled(per)}


def do_served(R, gs, cols):
    out = {}
    for pos in WT:
        A = served_frame(pos, R, gs, cols)
        t = served_compare(A)
        tg = served_compare(A, np.abs(A["jump"]) >= J.TARGET)
        ctl = served_compare({**A, "cand": A["served"]})
        assert ctl["pooled"]["gain"] == 0.0
        last = {int(Y): round(float(A["b"][A["season"] == Y][-1]), 3) for Y in SEASONS if (A["season"] == Y).any()}
        out[pos] = {"rows": int(len(A["y"])), "served_mae": round(float(np.abs(A["served"] - A["y"]).mean()), 4),
                    "rank_served": int(A["rank_served"].sum()), "b_end_of_season": last,
                    **pos_result({pos: t})[pos], "targeted": brief(tg["pooled"])}
        log(f"served_layer {pos}: rows {out[pos]['rows']} served MAE {out[pos]['served_mae']} pooled {out[pos]['pooled']} "
            f"b {last}")
    (WORK / "served.json").write_text(json.dumps(out, indent=1))
    return out


# ---------------------------------------------------------------------------
def coverage(R, cols):
    D = R.D
    out = {}
    for p in X.SKILL:
        g = D.graded & (D.pos == p) & np.isin(D.season, SEASONS)
        out[p] = {"by_season": {int(Y): {"n": int((g & (D.season == Y)).sum()),
                                         "nonzero": round(float((cols["rte"][g & (D.season == Y)] != 0).mean()), 4),
                                         "targeted": round(float((np.abs(cols["rte"][g & (D.season == Y)]) >= J.TARGET).mean()), 4)}
                                for Y in SEASONS},
                  "nonzero": round(float((cols["rte"][g] != 0).mean()), 4),
                  "r_snap_jump": round(float(np.corrcoef(cols["rte"][g], cols["snap"][g])[0, 1]), 4),
                  "r_snap_jump_nonzero": round(float(np.corrcoef(cols["rte"][g & (cols["rte"] != 0)], cols["snap"][g & (cols["rte"] != 0)])[0, 1]), 4),
                  "sd_rte": round(float(cols["rte"][g].std()), 4), "sd_snap": round(float(cols["snap"][g].std()), 4)}
        k = g & (D.season <= 2025)
        out[p]["r_real_jump_2021_25"] = round(float(np.corrcoef(cols["rte"][k], cols["real"][k])[0, 1]), 4)
        out[p]["depth_change_rows"] = int((g & (cols["depth"] == 1)).sum())
        # the mirror check: our snap jump against the row's om_b_snap_jump (own_model.trend)
        own = R.cols.col("om_b_snap_jump")
        out[p]["mirror_max_abs_diff"] = float(np.max(np.abs(own[g] - cols["snap"][g])))
    return out


def record(reg, variant, result):
    e = reg.entry(IDEA, variant)
    if e is None:
        raise KeyError(variant)
    if e["result"] is None and not os.environ.get("I2_DRY"):      # I2_DRY=1: a look before the result lines
        reg.record(IDEA, variant, result)


def report(R, cols, gs):
    reg = P.Registry(REG)
    D = R.D
    res = {"scored_in": "own_model (scripts/own_model.py), own_model_exp.Runner.run; rolling origin 2021-26",
           "estimator": est.pick(), "coverage": coverage(R, cols), "variants": {}, "pick_right": {}, "verdict": {}}
    ctl = get_pred(R, "control_rewalk", cols)
    k = D.graded & np.isin(D.pos, WT) & ~np.isnan(R.base)
    res["control"] = {"max_abs_diff": float(np.nanmax(np.abs(ctl[k] - R.base[k]))),
                      **{p: tab(R, ctl, WT)[p]["pooled"]["gain"] for p in WT}}
    assert res["control"]["max_abs_diff"] == 0.0 and all(res["control"][p] == 0.0 for p in WT), "control is not 0"
    log("control re-walked: exactly 0", res["control"])
    targ = np.abs(cols["rte"]) >= J.TARGET
    prim = get_pred(R, PRIMARY, cols)
    for name, (extra, positions, ov) in VARIANTS.items():
        if name == "control_rewalk":
            continue
        pred = get_pred(R, name, cols)
        seasons = tuple(Y for Y in SEASONS if Y <= 2025) if name == "real_route_jump_add" else SEASONS
        t = tab(R, pred, positions, seasons=seasons)
        tcol = cols["real"] if name == "real_route_jump_add" else cols["rte"]
        tt = tab(R, pred, positions, mask=np.abs(tcol) >= J.TARGET, seasons=seasons)
        r = pos_result(t)
        for p in positions:
            r[p]["targeted"] = brief(tt[p]["pooled"])
            r[p]["pick_right"] = pick_right(R, pred, p, seasons)
        res["variants"][name] = r
        log(name, json.dumps({p: {"pooled": r[p]["pooled"], "wt": r[p]["won_or_tied"], "targeted": r[p]["targeted"],
                                  "close": {q: r[p]["pick_right"][q] for q in ("close_pairs", "close_control", "close_candidate", "close_diff", "close_se")}}
                              for p in positions}))
        if name == PRIMARY:
            for p in positions:
                v = P.verdict(t[p]["seasons"], subset=tt[p]["pooled"], sound=SOUND, registry_entry=reg.entry(IDEA, PRIMARY))
                res["verdict"][p] = {q: v[q] for q in ("adopt", "path", "two_se", "small_win", "reasons", "watch",
                                                      "expected_realised", "realised_factor", "wins_or_ties",
                                                      "seasons_needed", "season_block", "season_count_ok", "registry", "current")}
                res["verdict"][p]["pooled"] = brief(v["pooled"])
                res["verdict"][p]["subset"] = brief(tt[p]["pooled"])
                log(f"VERDICT {p}: adopt {v['adopt']} path {v['path']} watch {v['watch']} expected_realised "
                    f"{v['expected_realised']} | 2-SE {v['two_se']} | small {v['small_win']} | sound {v['reasons']}")
        record(reg, name, {p: {"pooled": r[p]["pooled"], "won_or_tied": r[p]["won_or_tied"],
                               "seasons": {Y: (d["pct"], d["z"]) for Y, d in r[p]["seasons"].items()},
                               "targeted": r[p]["targeted"],
                               "close_pick_right": {q: r[p]["pick_right"][q] for q in ("close_pairs", "close_control", "close_candidate", "close_diff", "close_se")},
                               **({"verdict": {q: res["verdict"][p][q] for q in ("adopt", "path", "watch", "expected_realised")}} if name == PRIMARY else {})}
                           for p in positions})
    # slices on the primary's predictions (Runner.slice)
    flags = np.array([V.events(r)["teammate_out"] for r in R.rows], bool)
    masks = {"slice_teammate_out": flags, "slice_depth_change": cols["depth"] == 1,
             "slice_jump_up": cols["rte"] >= J.TARGET, "slice_jump_down": cols["rte"] <= -J.TARGET}
    res["slices"] = {}
    for name, mk in masks.items():
        s = R.slice(name, prim, mk, positions=WT)
        ts = tab(R, prim, WT, mask=mk)
        res["slices"][name] = {p: {**brief(s[p]), "seasons": {int(Y): (d["n"], d["pct"], d["z"]) for Y, d in ts[p]["seasons"].items()}} for p in WT}
        record(reg, name, {p: brief(s[p]) for p in WT})
    # served layer
    sp = WORK / "served.json"
    if sp.exists():
        res["served_layer"] = json.loads(sp.read_text())
        record(reg, "served_layer", {p: {"pooled": d["pooled"], "won_or_tied": d["won_or_tied"], "targeted": d["targeted"],
                                         "rows": d["rows"], "served_mae": d["served_mae"]} for p, d in res["served_layer"].items()})
    else:
        res["served_layer"] = {"not_run": "walk-forward files could not be rebuilt"}
        record(reg, "served_layer", res["served_layer"])
    ev, ps = views(R, prim, gs)
    res["views"] = {"events": ev, "player_season": ps}
    OUT_JSON.write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n")
    log("written", OUT_JSON)
    return res


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "report"
    R = runner()
    cols = build_cols(R)
    gs = gsis_of(R)
    if cmd == "prep":
        log(json.dumps(coverage(R, cols), indent=1))
        get_pred(R, "control_rewalk", cols)
    elif cmd == "walk":
        for n in sys.argv[2:]:
            get_pred(R, n, cols)
    elif cmd == "served":
        do_served(R, gs, cols)
    else:
        report(R, cols, gs)


if __name__ == "__main__":
    main()
