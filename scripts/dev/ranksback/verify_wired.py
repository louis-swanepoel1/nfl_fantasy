"""Ranks back, build check (offline; numpy): the wired own_model (rank inputs, RB/WR 3-day gate, TE ungated, both
models median) against the research numbers of reports/research_ranks_back.md, sections 2-3, on identical rows.

    LEDGER_DIR=.cache/ranksback/ledger python3 scripts/dev/ranksback/verify_wired.py walk     # -> .cache/ranksback/wired.npz
    python3 scripts/dev/ranksback/verify_wired.py score                                        # -> .cache/ranksback/wired.json + tables
    python3 scripts/dev/ranksback/verify_wired.py score --rb-export PATH                       # served RB at another export's stack weights
    python3 scripts/dev/ranksback/verify_wired.py rbstack OLD_WF_DIR NEW_WF_DIR               # served RB after the stack refit

walk   own_model_eval.augmented_rows (FIELDS_VERSION 15: own_model.add_ecr, the live reader) walked as the champion
       walk stores it (setup_champ.walk: own_model_eval.fit_gated / predict_gated, weekly refit), plus the rank-free
       control walk (own_model.rank_free) on the same rows.
score  the research harness's frame (research_ranks_back.Frame: the blend's graded walk-forward rows, labels, SE by
       team-game, seasons pooled with equal weights): the Base alone (wired vs control) and served (the Base member and
       the line lean, today's RB stack weights), plus the no-change control.
rbstack the served RB number from the rebuilt walk-forward file (stack refitted with the ranked Base) against the
       FIELDS_VERSION 14 file, on identical rows.
"""
from __future__ import annotations

import gzip
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1]
ROOT = SCRIPTS.parent
sys.path[:0] = [str(SCRIPTS), str(SCRIPTS / "fsg"), str(SCRIPTS / "dev" / "bakeoff"), str(SCRIPTS / "dev" / "bakeoff" / "ranks")]

OUT = ROOT / ".cache" / "ranksback"
SKILL = ("RB", "WR", "TE")
TARGETS = (2021, 2022, 2023, 2024, 2025, 2026)


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def walk():
    import calibrate as C
    import champ as CH
    import own_model as OM
    import own_model_eval as E
    rows = E.augmented_rows(log)
    CH.Champion().keyed(rows)
    D = C.Data(rows, C.opponents())
    cols = E.Cols(D)
    wired, ctrl = np.full(D.n, np.nan), np.full(D.n, np.nan)
    for s in TARGETS:
        for w in range(2, C.LAST_WEEK.get(s, 18) + 1):
            test_all = D.trainable & (D.season == s) & (D.week == w)
            train = (D.season < s) | ((D.season == s) & (D.week < w))
            for pos in SKILL:
                test = test_all & (D.pos == pos)
                if not test.any():
                    continue
                for out, names in ((wired, OM.FEATURES[pos]), (ctrl, OM.rank_free(pos))):
                    pair = E.fit_gated(D, cols, train, pos, s, names, OM.RIDGE.get(pos, 1.0))
                    out[test] = E.predict_gated(D, cols, pair, test, pos, names)
        log("walked", s)
    keys = np.array([f"{r['season']}|{r['week']}|{r.get('pid')}" for r in rows])
    ranked = np.array([OM.uses_ranks(OM.clean_row(r)) for r in rows])
    has = np.array([r.get("ecr_wk_l") is not None for r in rows])
    age = np.array([np.nan if r.get(OM.ECR_AGE) is None else float(r[OM.ECR_AGE]) for r in rows])
    np.savez_compressed(OUT / "wired.npz", keys=keys, wired=wired, control=ctrl, ranked=ranked, has=has, age=age)
    log("saved", OUT / "wired.npz")


def _pct(c):
    if c is None:
        return "n/a"
    z = "n/a" if c["z"] is None else f"{c['z']:.1f}"
    return f"{100 * c['pct']:+.2f}% (z {z})"


def score():
    import research_ranks_back as RB
    rows, _ = RB.load_rows()
    W = dict(np.load(OUT / "wired.npz"))
    base = {"keys": W["keys"], "control": W["control"], "wired": W["wired"]}
    out = {}
    lines = ["| Pos | View | Pooled | Won/tied | 2021 .. 2026 (%) | 2025 | 2026 | 2-SE / sound |", "|---|---|---|---|---|---|---|---|"]
    for pos in SKILL:
        F = RB.Frame(pos, rows, base)
        champ0 = F.champ0
        bc, st = F.base["control"], F.ser("champ")
        k = ~np.isnan(bc) & ~np.isnan(st)
        wired = F.base["wired"]
        wv = np.where(np.isnan(wired), champ0, wired)
        ctrl_served = RB.served(F, champ0)
        res = {
            "control (no change)": RB.compare(F.y, ctrl_served, ctrl_served, F.season, F.clus),
            "Base alone vs stored champion": RB.compare(F.y, champ0, wv, F.season, F.clus),
            "Base alone vs our rank-free walk": RB.compare(F.y, np.where(np.isnan(bc), champ0, bc), wv, F.season, F.clus),
            "served": RB.compare(F.y, ctrl_served, RB.served(F, wv), F.season, F.clus),
        }
        jj = {kk: i for i, kk in enumerate(W["keys"])}
        ix = np.array([jj.get(kk, -1) for kk in F.keys])
        ranked = np.where(ix >= 0, W["ranked"][np.maximum(ix, 0)], False)
        out[pos] = {"rows": int(F.n), "champ_repro_max_abs": float(np.max(np.abs(bc[k] - st[k]))) if k.any() else None,
                    "champ_repro_rows": int(k.sum()), "ranked_share": float(ranked.mean()),
                    "ranked_share_by_season": {int(s): float(ranked[F.season == s].mean()) for s in TARGETS},
                    "fresh3_share_research": {int(s): float((F.age[F.season == s] <= 3).mean()) for s in TARGETS},
                    "tables": res}
        for name, c in res.items():
            lines.append(f"| {pos} | {name} " + RB.fmt_c(c))
    (OUT / "wired.json").write_text(json.dumps(out, indent=1, default=float))
    print("\n".join(lines))
    for pos in SKILL:
        print(pos, {k: v for k, v in out[pos].items() if k != "tables"})


def rbstack(old_dir, new_dir):
    """Served RB from the stored walk-forward series: old (FIELDS_VERSION 14) vs new (15, the stack refitted with
    the ranked Base), each with its own champion, shift and lean, on rows both have."""
    import research_ranks_back as RB
    rows, _ = RB.load_rows()
    W = dict(np.load(OUT / "wired.npz"))
    base = {"keys": W["keys"], "control": W["control"], "wired": W["wired"]}
    res = {}
    frames = {}
    for tag, d in (("old", old_dir), ("new", new_dir)):
        RB.BT = Path(d)
        frames[tag] = RB.Frame("RB", rows, base)
    Fo, Fn = frames["old"], frames["new"]
    common = sorted(set(Fo.keys) & set(Fn.keys))
    io = {k: i for i, k in enumerate(Fo.keys)}
    inn = {k: i for i, k in enumerate(Fn.keys)}
    a, b = np.array([io[k] for k in common]), np.array([inn[k] for k in common])

    def served_stack(F):
        r3, e3, rm = F.ser("R3"), F.ser("E3"), F.ser("R3m")
        raw = np.where(~np.isnan(rm) & ~np.isnan(r3), r3, e3)
        out = F.shift(raw)
        return F.lean(out, F.champ0)[0]
    so, sn = served_stack(Fo)[a], served_stack(Fn)[b]
    y, season, clus = Fo.y[a], Fo.season[a], Fo.clus[a]
    res["control"] = RB.compare(y, so, so, season, clus)
    res["served RB, stack refitted with the ranked Base"] = RB.compare(y, so, sn, season, clus)
    res["Base member alone (new champ vs old champ)"] = RB.compare(y, Fo.champ0[a], Fn.champ0[b], season, clus)
    for n, c in res.items():
        print(f"| RB | {n} " + RB.fmt_c(c))
    (OUT / "wired_rbstack.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    import research_ranks_back as _RB
    sys.argv = _RB.rb_export_arg(sys.argv)          # sets research_ranks_back.RB_EXPORT, which score's RB reads
    cmd = sys.argv[1] if len(sys.argv) > 1 else "score"
    if cmd == "walk":
        walk()
    elif cmd == "score":
        score()
    elif cmd == "rbstack":
        rbstack(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit(__doc__)
