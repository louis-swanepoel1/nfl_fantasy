#!/usr/bin/env python3
"""frame.py: the scoring frame of the RB return-points test (reports/rb_return_points.md; idea rb_return_points,
reports/registry/rb_return_points_20261226.jsonl). Offline, numpy. Scores no variant and records nothing.

    RBRET_TREE=<private tree> python scripts/dev/rbret/frame.py rows    # own_model's RB rows at FIELDS_VERSION 21 -> om_rows_RB.json.gz
    RBRET_TREE=<private tree> python scripts/dev/rbret/frame.py build   # the frame -> frame_RB.npz, frame_meta.json

RBRET_TREE: a `git archive` of this branch with its own .cache (this worktree's .cache is a symlink, so nothing is
run or written there): .cache/blend/mat/mat_RB.npz built by dev/bakeoff/data.build from the version-21 store and
blend-train's labels, .cache/blend/wf/RB.json.gz and .cache/bakeoff/champ.json.gz from blend-train's head, the raw
files and matrix_rows_2026_*.json the champion's rows are rebuilt from. RBRET_OUT: where the files go (scratch).

The frame, as the registration fixes it: graded RB rows 2021-26 with a rank-free number; the CONTROL is the RB number
served today: the ranked recipe R3 where the weekly rank is fresh (own_model.rank_fresh, 3 days), else the rank-free
E3, each plus its walk-forward median shift (train_blend.shift_const: earlier graded rows, more than 300), floored at
0, then leaned to the Base model by blend_model.lean_weight_for (RB: the flat Base share 0.30 + 0.10 x the line term).
om_ret is joined from own_model's rebuilt rows (fsg.champ.Champion.rows: the store's own row source and key rule)."""
import gzip
import json
import os
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

TREE = Path(os.environ.get("RBRET_TREE") or "/tmp/claude-0/s/411218860976/scratchpad/rbret/tree").resolve()
OUT = Path(os.environ.get("RBRET_OUT") or TREE.parent)
BAKE = TREE / "scripts" / "dev" / "bakeoff"
for p in (TREE / "scripts", TREE / "scripts" / "dev", TREE / "scripts" / "fsg", BAKE, BAKE / "ranks", BAKE / "lines",
          BAKE / "audit", TREE / "scripts" / "dev" / "blendfix2", TREE / "scripts" / "dev" / "lpts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

POS = "RB"
T = (2021, 2022, 2023, 2024, 2025, 2026)
SEASON, WEEK = 2026, 15          # blend-train's last_run.json: the latest graded week
RETURNER = 0.5                   # the registered targeted rows: om_ret >= 0.5
CLOSE = 2.0
TOP = 24
ROW_FIELDS = ("om_ret", "om_g", "om_ppg", "om_lead", "om_csh_c", "om_xpts_cq", "om_newteam", "om_back", "om_mate_out",
              "om_qchg", "om_newqb", "qb_good_delta", "om_miss", "implied", "ecr_wk_age", "ecr_wk_na", "om_fv")
ROWS_FILE = OUT / "om_rows_RB.json.gz"
FRAME = OUT / "frame_RB.npz"
META = OUT / "frame_meta.json"


def private():
    if (TREE / ".cache").is_symlink():
        raise SystemExit(f"{TREE}/.cache is a symlink: run from a private tree (RBRET_TREE)")


def rows():
    """own_model's RB rows at today's FIELDS_VERSION, every season 2020-26 (Champion.rows: fields stripped and
    rebuilt from the raw history, keyed as the store keys them), with five returner rows' earlier games for the
    point-in-time check."""
    private()
    import train_weekly as TW
    TW.pin_last_week(SEASON, WEEK)
    import champ as CH
    import own_model as OM
    C = CH.Champion()
    out, keep = {}, []
    for s in range(2020, SEASON + 1):
        rs = [r for r in C.rows(s) if r.get("pos") == POS]
        for r in rs:
            out[f"{r['season']}|{r['week']}|{r['pid']}"] = {c: r.get(c) for c in ROW_FIELDS}
        keep += [r for r in rs if isinstance(r.get("om_ret"), (int, float)) and r["om_ret"] >= RETURNER and s >= 2021]
        print(s, len(rs), flush=True)
    H = C.history()
    import random
    rng = random.Random(0)
    spot = []
    for r in rng.sample(keep, 5):
        past = H.before(r["pid"], r["season"], r["week"])
        cur = [(k, g["ret"]) for k, g in past if k[0] == r["season"]]
        prev = [(k, g["ret"]) for k, g in past if k[0] == r["season"] - 1]
        pw = OM.r4("PREV_W", POS)      # own_model.features' weight on last season's games
        redo = (sum(v for _, v in cur) + pw * sum(v for _, v in prev)) / (len(cur) + pw * len(prev) + 1.0)
        spot.append({"key": f"{r['season']}|{r['week']}|{r['pid']}", "name": r.get("name"), "om_ret": r["om_ret"],
                     "recomputed": redo, "games_this_season": len(cur), "games_last_season": len(prev),
                     "latest_game_used": list(max(k for k, _ in cur + prev)) if cur or prev else None,
                     "any_game_at_or_after_row": any(k >= (r["season"], r["week"]) for k, _ in cur + prev),
                     "return_points_in_the_row_week": next((g["ret"] for k, g in H.games[r["pid"]]
                                                            if k == (r["season"], r["week"])), None)})
    ROWS_FILE.write_bytes(gzip.compress(json.dumps({"fields_version": OM.FIELDS_VERSION, "rows": out, "spot": spot}).encode()))
    print(json.dumps(spot, indent=1))
    print("wrote", ROWS_FILE, len(out))


def shifts(M, p, np):
    """Per row, the walk-forward median shift of series p (train_blend.shift_const), and the rows behind it."""
    k = M.graded & np.isin(M.season, T) & ~np.isnan(p)
    sw = M.season * 100 + M.week
    out = np.zeros(M.n)
    for q in np.unique(sw[k]):
        past = k & (sw < q)
        if past.sum() > 300:
            out[sw == q] = float(np.median((M.y - p)[past]))
    return out


def build():
    private()
    import numpy as np
    import blend_model as BM
    import own_model as OM
    import train_blend as TB
    import train_weekly as TW
    mat, wf = TREE / ".cache" / "blend" / "mat", TREE / ".cache" / "blend" / "wf"
    I = TB.Inputs(POS, root=mat, wf_dir=wf)
    M = I.M
    st = I.store()
    assert st["inputs"]["fields"] == OM.FIELDS_VERSION == 21, (st["inputs"], OM.FIELDS_VERSION)
    key = np.array([TB.wf_key(s, w, p) for s, w, p in zip(M.season, M.week, M.pid)])
    e3, r3, r3m, e6 = I.wf("E3"), I.wf("R3"), I.wf("R3m"), I.wf("E6")
    # The Base model's number: the walk-forward file's own "champ" series where it holds the row (the weeks the
    # weekly job appended), else the matrix's column (champ.json.gz), as train_weekly.guard_served and
    # dev/rainx/rainx.frame read it. train_blend.Inputs.wf("champ") reads the matrix first: the two differ where
    # both hold a row (reported below).
    ch_wf = np.array([(lambda v: np.nan if v is None else float(v))(st["series"].get("champ", {}).get(k)) for k in key])
    champ = np.where(np.isnan(ch_wf), M.champ, ch_wf)
    mem = {n: I.wf(n) for n in ("L2", "L3", "H1", "H5", "A4", "M1")}
    ok = M.graded & np.isin(M.season, T) & ~np.isnan(e3) & ~np.isnan(champ)
    ranked, fresh = I.ranked(), I.fresh()
    has_r3 = ~np.isnan(r3) & (np.abs(r3 - e3) > 1e-12)
    s3, sr = shifts(M, e3, np), shifts(M, r3, np)
    e3s, r3s = np.maximum(e3 + s3, 0.0), np.maximum(r3 + sr, 0.0)

    # ---- om_ret and the lean's row fields, from own_model's rebuilt rows
    d = json.loads(gzip.decompress(ROWS_FILE.read_bytes()))
    assert d["fields_version"] == 21
    R = d["rows"]
    col = lambda c: np.array([(lambda v: float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else np.nan)(
        (R.get(k) or {}).get(c)) for k in key])  # noqa: E731
    joined = np.array([k in R for k in key])
    om_ret = col("om_ret")
    parity = {}
    for c in ("om_g", "om_ppg", "om_lead", "om_csh_c", "om_xpts_cq", "implied"):      # the same rows as the matrix's?
        a, b = col(c), M.L[:, M.legacy.index(c)].astype(float)
        both = ok & ~np.isnan(a) & ~np.isnan(b)
        parity[c] = {"rows": int(both.sum()), "max_diff": float(np.max(np.abs(a - b)[both])),
                     "one_side_only": int((ok & (np.isnan(a) != np.isnan(b))).sum())}
    implied = M.L[:, M.legacy.index("implied")].astype(float)

    def serve(use):
        raw = np.where(use, r3s, e3s)
        lw = np.zeros(M.n)
        for i in np.where(ok)[0]:
            row = {"om_ret": None if np.isnan(om_ret[i]) else float(om_ret[i])}
            lw[i] = BM.lean_weight_for(None if np.isnan(implied[i]) else float(implied[i]), POS, row)
        return np.maximum((1.0 - lw) * raw + lw * champ, 0.0), raw, lw

    use = fresh.copy()                                 # the registered control: the rank only when fresh
    control, raw, lw = serve(use)
    pub, pub_raw, _ = serve(has_r3)                    # the published convention: R3 wherever it has a rank
    assert float(np.max(np.abs(control - control)[ok])) == 0.0
    err = np.abs(control - M.y)
    assert float(np.sum(err[ok] - err[ok])) == 0.0, "control is not 0 against itself"

    # ---- against the published series: main's own standard-library rebuild (train_weekly.guard_served) of the
    # file, and train_blend.stored_numbers' unleaned shipped number
    G = TW.guard_served(st, TW.guard_matrix(mat, POS), POS, seasons=T)
    g = np.array([G.get((int(s), int(w), str(p)), (np.nan,))[0] for s, w, p in zip(M.season, M.week, M.pid)])
    both = ok & ~np.isnan(g)
    S = TB.stored_numbers(I)
    ship = np.asarray(S["ship"], float)
    checks = {
        "control_vs_itself": 0.0,
        "published_convention_vs_guard_served": {"rows": int(both.sum()), "rows_only_one_side": int((ok != ~np.isnan(g)).sum()),
                                                 "max_diff": float(np.max(np.abs(pub - g)[both]))},
        "unleaned_vs_stored_numbers_ship": {"rows": int((ok & ~np.isnan(ship)).sum()),
                                            "max_diff": float(np.nanmax(np.abs(pub_raw - ship)[ok])),
                                            "max_diff_ranked_rows": float(np.nanmax(np.abs(pub_raw - ship)[ok & ranked]))},
        "control_vs_published_convention": {"rows_differ": int((ok & (np.abs(control - pub) > 1e-9)).sum()),
                                            "max_diff": float(np.max(np.abs(control - pub)[ok])),
                                            "ranked_not_fresh_rows": int((ok & has_r3 & ~fresh).sum())},
        "unranked_rows": int((ok & ~ranked).sum()), "unranked_rows_where_r3_differs_from_e3": int((ok & ~ranked & has_r3).sum()),
        "base_number_source": (lambda b: {"from_wf_file": int((ok & ~np.isnan(ch_wf)).sum()), "in_both": int(b.sum()),
                                          "in_both_max_diff": float(np.max(np.abs(ch_wf - M.champ)[b])) if b.any() else 0.0,
                                          "in_both_mean_abs_diff": float(np.mean(np.abs(ch_wf - M.champ)[b])) if b.any() else 0.0,
                                          "in_both_weeks": sorted({f"{s}|{w}" for s, w in zip(M.season[b].tolist(), M.week[b].tolist())})})(
            ok & ~np.isnan(ch_wf) & ~np.isnan(M.champ)),
        "legacy_parity_rows_vs_matrix": parity}

    # ---- flags
    sw = M.season * 100 + M.week
    top, lead = np.zeros(M.n, bool), np.zeros(M.n, bool)
    for q in np.unique(sw[ok]):
        m = np.where(ok & (sw == q))[0]
        top[m[np.argsort(-control[m], kind="stable")[:TOP]]] = True
        for t in set(M.team[m].tolist()):
            mt = m[M.team[m] == t]
            lead[mt[np.argmax(control[mt])]] = True
    k = ok
    np.savez_compressed(
        FRAME, key=key[k], season=M.season[k], week=M.week[k], pid=M.pid[k], team=M.team[k], cluster=M.cluster[k],
        sw=sw[k], y=M.y[k], control=control[k], raw=raw[k], lean_w=lw[k], champ=champ[k], e3=e3[k], r3=r3[k],
        r3m=r3m[k], e6=e6[k], shift_e3=s3[k], shift_r3=sr[k], e3s=e3s[k], r3s=r3s[k], use_r3=use[k], fresh=fresh[k],
        ranked=ranked[k], has_r3=has_r3[k], om_ret=om_ret[k], om_ret_joined=joined[k], top24=top[k], lead=lead[k],
        implied=implied[k], published=pub[k], champ_matrix=M.champ[k], row=np.where(k)[0], **{"m_" + n: v[k] for n, v in mem.items()})
    r = np.nan_to_num(om_ret[k])
    per = {int(s): {"n": int((M.season[k] == s).sum()), "returners": int(((M.season[k] == s) & (r >= RETURNER)).sum()),
                    "weeks": [int(x) for x in sorted(set(M.week[k & (M.season == s)].tolist()))][-1]} for s in T}
    meta = {"frame_path": str(FRAME), "pos": POS, "n": int(k.sum()), "seasons": per, "fields_version": OM.FIELDS_VERSION,
            "wf_fields": st["inputs"]["fields"], "matrix_rows": int(M.n), "graded_rows_2021_26": int((M.graded & np.isin(M.season, T)).sum()),
            "om_ret": {"joined": int(joined[k].sum()), "missing": int((~joined[k]).sum()), "null_in_row": int((joined[k] & np.isnan(om_ret[k])).sum()),
                       "with_history": int((r > 0).sum()), "returners": int((r >= RETURNER).sum())},
            "rank": {"fresh": int(fresh[k].sum()), "ranked": int(ranked[k].sum()), "served_r3": int(use[k].sum())},
            "lead_rows": int(lead[k].sum()), "top24_rows": int(top[k].sum()),
            "lean_weight": {"min": float(lw[k].min()), "max": float(lw[k].max()), "mean": float(lw[k].mean())},
            "control_mae": float(np.mean(np.abs(control - M.y)[k])), "checks": checks, "spot": d["spot"]}
    META.write_text(json.dumps(meta, indent=1) + "\n")
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    {"rows": rows, "build": build}[sys.argv[1]]()
