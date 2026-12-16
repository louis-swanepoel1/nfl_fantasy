"""Triggered recency: score the registered form on the Blend's served number (offline; numpy).
reports/research_triggered_recency.md; registry reports/registry/triggered_recency_20261216.jsonl.

    PY scripts/dev/trigrec/score.py [POS ...]    # .cache/trigrec/score.json and the tables (default RB WR TE)

Base: origin/blend-train's walk-forward 'ship' series on the matrices it was fitted on (.cache/blend/mat, wf),
served as blend_model serves this week's row today: the line lean, the QB-change lean at TE and WR, no return lean
where the rank member reads om_ret (WR). Candidate: base x blend_model.trigger_recent's factor (the same function
the live scorer calls), at each w of blend_model.TRIG_GRID. Rolling origin 2021-26, identical graded rows, paired,
SE clustered by team-game, seasons pooled equally (bakeoff score.compare); the control must be exactly 0.
The pick: per position the grid's w with the largest pooled gain on 2021-25 (ties: the smaller); 2026 is out of
sample for it. Verdict: protocol.verdict per position on 2021-26, targeted rows = rows the form moves.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BAKE = ROOT / "scripts" / "dev" / "bakeoff"
for p in (ROOT / "scripts", ROOT / "scripts" / "dev", BAKE, BAKE / "ranks", BAKE / "lines", BAKE / "audit",
          ROOT / "scripts" / "dev" / "blendfix2"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import blend_model as BM  # noqa: E402
import common2 as C2  # noqa: E402
import protocol as P  # noqa: E402

MAT, WF = ROOT / ".cache" / "blend" / "mat", ROOT / ".cache" / "blend" / "wf"
WORK = ROOT / ".cache" / "trigrec"
REG = ROOT / "reports" / "registry" / "triggered_recency_20261216.jsonl"
SOUND = ("a player whose situation changed inside his last 4 games (return, QB, key teammate, team, play caller, "
         "role jump): his season average mixes two roles, his last 4 games hold the new one")
TRIGS = ("return", "qb", "mate", "team", "caller", "jump")


def colv(M, c):
    leg = list(M.legacy)
    if c == "week":
        return M.week.astype(float)
    if c in M.ci:
        return C2.col(M, c)
    if c in leg:
        return M.L[:, leg.index(c)].astype(float)
    return None


def row_dicts(M):
    names = tuple(dict.fromkeys(BM.TRIGGER_RECENT_COLS + tuple(BM.QB_LEAN_COLS)))
    cols = {c: colv(M, c) for c in names}
    cols = {c: v for c, v in cols.items() if v is not None}
    return [{c: (None if np.isnan(v[i]) else float(v[i])) for c, v in cols.items()} for i in range(M.n)]


def base_served(pos, M, raw, champ, rows, ret):
    imp = M.L[:, list(M.legacy).index("implied")]
    out = raw.copy()
    for i in range(M.n):
        if np.isnan(raw[i]) or np.isnan(champ[i]):
            continue
        w = BM.lean_weight_for(None if np.isnan(imp[i]) else float(imp[i]), pos, rows[i], ret=ret)
        out[i] = BM.lean(float(raw[i]), None, float(champ[i]), None, w)[0]
    return out


def brief(c):
    return {x: c.get(x) for x in ("n", "pct", "z", "gain", "se")}


def per_season(f):
    return {int(s): d for s, d in f["seasons"].items()}


def main():
    import train_blend as TB
    WORK.mkdir(parents=True, exist_ok=True)
    reg = P.Registry(REG)
    out_path = WORK / "score.json"
    res = json.loads(out_path.read_text()) if out_path.exists() else {}
    for pos in (sys.argv[1:] or ("RB", "WR", "TE")):
        I = TB.Inputs(pos, root=MAT, wf_dir=WF)
        M = I.M
        S = TB.stored_numbers(I)
        raw, champ = np.asarray(S["ship"], float), np.asarray(S["champ"], float)
        rows = row_dicts(M)
        ret = not (pos in BM.RANK_RET_POS)
        base = base_served(pos, M, raw, champ, rows, ret)
        k = M.graded & np.isin(M.season, C2.T) & ~np.isnan(base) & ~np.isnan(champ)
        # r - 1 on triggered rows (w = 1 gives factor = r), and on every row with a ratio (the flat reference)
        d_trig = np.zeros(M.n)
        d_all = np.zeros(M.n)
        fired = {t: np.zeros(M.n, bool) for t in TRIGS}
        for i, r in enumerate(rows):
            f, tr = BM.trigger_recent(r, pos, w=1.0, on=(pos,))
            for t in tr:
                fired[t][i] = True
            if f is not None:
                d_trig[i] = f - 1.0
            rr = BM.recent_ratio(r)
            if rr is not None:
                d_all[i] = rr - 1.0
        anytrig = np.any(list(fired.values()), axis=0)
        moved = d_trig != 0
        cand = lambda w, d=d_trig: np.where(np.isnan(base), base, np.maximum(base * (1 + w * d), 0.0))  # noqa: E731
        out = {"rows": int(k.sum()), "triggered": int((k & anytrig).sum()), "moved": int((k & moved).sum()),
               "fired": {t: int((k & m).sum()) for t, m in fired.items()}, "grid": {}}
        print(f"\n### {pos}: {out['rows']} graded rows, served MAE {np.abs(M.y[k] - base[k]).mean():.3f}; "
              f"triggered {out['triggered']}, moved {out['moved']}; fired {out['fired']}")
        ctl = C2.evaluate(M, pos, base, base, k, moved)
        assert ctl["pooled"]["gain"] == 0.0, "control is not 0"
        reg.record("triggered_recency", "control", {pos: 0.0})
        print(C2.HEADER.replace("Affected", "Moved"))
        print(C2.row("control", ctl))
        pre = k & (M.season <= 2025)
        best = None
        for w in BM.TRIG_GRID:
            c = cand(w)
            r = C2.evaluate(M, pos, base, c, k, moved)
            p25 = C2.cmp(M, base, c, pre)
            print(C2.row(f"w {w:.2f}", r) + f" 2021-25 {100 * p25['pct']:+.3f}% (z {p25.get('z') or 0:+.1f})")
            out["grid"][str(w)] = {"pooled": brief(r["pooled"]), "pre": brief(p25), "moved": brief(r["targeted"]),
                                   "moved_st": brief(r["targeted_st"]), "top12": brief(r["top12"]),
                                   "top24": brief(r["top24"]), "won_or_tied": r["pooled"]["won_or_tied"],
                                   "seasons": {int(s): (d["pct"], d.get("z")) for s, d in r["pooled"]["seasons"].items()}}
            reg.record("triggered_recency", f"w {w:.2f} fixed", {pos: out["grid"][str(w)]["pooled"]})
            if best is None or p25["pct"] > best[1] + 1e-12:
                best = (w, p25["pct"])
        w = best[0]
        c = cand(w)
        full = C2.cmp(M, base, c, k)
        sub = C2.cmp(M, base, c, k & moved)
        v = P.verdict(per_season(full), subset=sub, sound=SOUND, registry_entry=reg.entry("triggered_recency", "grid pick 2021-25 per position"))
        trig_z = sub.get("z")
        harmful = (full.get("z") or 0) < -2 or (trig_z or 0) < -2
        out["pick"] = {"w": w, "pooled": brief(full), "moved": brief(sub), "y2026": brief(per_season(full).get(2026, {})),
                       "adopt": v["adopt"], "path": v["path"], "two_se": v["two_se"], "small_win": v["small_win"],
                       "reasons": v["reasons"], "registry": v.get("registry"), "wins_or_ties": v["wins_or_ties"],
                       "clearly_harmful": bool(harmful), "on": not harmful}
        print(f"PICK w {w}: pooled {100 * full['pct']:+.3f}% (z {full.get('z')}), 2026 {per_season(full)[2026].get('pct')} "
              f"z {per_season(full)[2026].get('z')}, moved rows z {trig_z}; verdict adopt {v['adopt']} path {v['path']} "
              f"two_se {v['two_se']} small {v['small_win']} sound-fail {v['reasons']}; clearly harmful {harmful}")
        reg.record("triggered_recency", "grid pick 2021-25 per position", {pos: out["pick"]})
        # the flat reference: the same lean on every row with a ratio, and on untriggered rows only
        flat = cand(w, d_all)
        untr = cand(w, np.where(anytrig, 0.0, d_all))
        out["flat"] = {"all": brief(C2.cmp(M, base, flat, k)), "untriggered_only": brief(C2.cmp(M, base, untr, k)),
                       "untriggered_moved": brief(C2.cmp(M, base, untr, k & (untr != base)))}
        reg.record("triggered_recency", "all rows w picked", {pos: out["flat"]})
        print("flat (all rows with a ratio):", out["flat"])
        # each trigger alone, direction, events
        out["by_trigger"], out["views"] = {}, {}
        for t, m in fired.items():
            out["by_trigger"][t] = brief(C2.cmp(M, base, c, k & m & moved))
        out["by_trigger"]["two or more"] = brief(C2.cmp(M, base, c, k & moved & (np.sum(list(fired.values()), axis=0) >= 2)))
        out["views"]["moved up"] = brief(C2.cmp(M, base, c, k & (d_trig > 0)))
        out["views"]["moved down"] = brief(C2.cmp(M, base, c, k & (d_trig < 0)))
        for name, col in (("QB change", None), ("a key teammate out", "a_mate_key_out"), ("returners (om_back)", "om_back"),
                          ("a new team (first game)", "a_ros_team_chg")):
            a = C2.affected(M, "qb_change") if col is None else (np.nan_to_num(colv(M, col)) > 0 if colv(M, col) is not None else None)
            if a is not None:
                out["views"][name] = brief(C2.cmp(M, base, c, k & a))
        for nm, d in list(out["by_trigger"].items()) + list(out["views"].items()):
            print(f"  {nm:26s} n {d.get('n') or 0:5d}  {100 * (d.get('pct') or 0):+.2f}% (z {d.get('z') or 0:+.1f})")
        # the 2026 rows that move most, and one pid's rows (the owner's example is looked up by the report, not here)
        i26 = np.where(k & moved & (M.season == 2026))[0]
        top = i26[np.argsort(-np.abs(c[i26] - base[i26]))[:10]]
        out["top2026"] = [{"pid": str(M.pid[i]), "team": str(M.team[i]), "week": int(M.week[i]),
                           "base": round(float(base[i]), 2), "new": round(float(c[i]), 2), "scored": round(float(M.y[i]), 2),
                           "ratio": round(1 + float(d_trig[i]), 3),
                           "triggers": [t for t in TRIGS if fired[t][i]]} for i in top]
        np.savez_compressed(WORK / f"served_{pos}.npz", base=base, d_trig=d_trig, d_all=d_all, k=k,
                            **{f"t_{t}": m for t, m in fired.items()})
        res[pos] = out
        out_path.write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
