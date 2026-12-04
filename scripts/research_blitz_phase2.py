"""Phase 2 of the blitz research (4 Dec 2026): the pre-registered quick check
(reports/registry/blitz_share_20261204.json) on own_model_exp's Runner. Offline; numpy.

    python scripts/research_blitz_phase2.py          # quick: control, V1_position_blitz, V1_lag2, V3 oracle
    python scripts/research_blitz_phase2.py --full   # full check of V1: rows rebuilt, every view

The full check rebuilds the om_* fields from raw data in memory (the shared .cache is read-only
here, so own_experiments.full_check's cache drop and BACKLOG log are not used) and judges V1 with
own_model_exp2.Lab: event subsets, the player-season view and the targeted rows.

Writes reports/research_blitz_share_phase2.json and the registry's JSON-lines results
(reports/registry/blitz_share_20261204_results.jsonl).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import own_model_eval as E  # noqa: E402
import own_model_exp as X  # noqa: E402
import protocol as P  # noqa: E402
from sources import ROOT  # noqa: E402

OUT = ROOT / "reports" / "research_blitz_share_phase2.json"
REG = P.REGISTRY_DIR / "blitz_share_20261204_results.jsonl"


def table(R, name):
    pred = R.blitz[name]["pred"]
    tab = E.by_pos_season(R.D, R.base, pred, positions=X.SKILL)
    out = {}
    for p in X.SKILL:
        v = R.blitz[name]["verdicts"][p]
        out[p] = {"pooled": {k: tab[p]["pooled"].get(k) for k in ("pct", "z", "gain", "se")},
                  "seasons": {str(s): {"pct": d.get("pct"), "z": P._z(d), "n": d.get("n")}
                              for s, d in tab[p]["seasons"].items()},
                  "targeted": {k: R.blitz[name]["targeted"][p].get(k) for k in ("n", "pct", "z")},
                  "adopt": v["adopt"], "path": v["path"], "two_se": v["two_se"], "small_win": v["small_win"],
                  "sound": v["reasons"], "wins_or_ties": v["wins_or_ties"]}
    return out


def main():
    if REG.exists():
        REG.unlink()
    reg = P.Registry(REG)
    t = time.time()
    R = X.Runner(registry=reg, primaries={"blitz_share": "V1_position_blitz"})
    R.idea = "control"
    X.fam_control(R)
    ctl = R.results["control (own_model as is)"]
    R.idea = "blitz_share"
    X.fam_blitz_share(R)
    out = {"control": {p: {"pct": d["pooled"]["pct"], "z": d["pooled"]["z"]} for p, d in ctl.items()},
           "variants": {n: {"coverage": R.blitz[n]["coverage"], "positions": table(R, n)} for n in R.blitz},
           "seconds": round(time.time() - t)}
    OUT.write_text(json.dumps(E._clean(out), indent=1))
    np.savez_compressed(ROOT / ".cache_blitz" / "phase2_preds.npz", base=R.base,
                        **{n.replace(" ", "_"): R.blitz[n]["pred"] for n in R.blitz})
    print(P.registry_table(reg.path))
    print(f"wrote {OUT}")


def rebuilt_rows(log=print):
    """own_model_eval.augmented_rows without its cache: om_* fields recomputed for every week."""
    from collections import defaultdict
    import calibrate as C
    import own_model as OM
    rows = C.load_rows()
    hist = E.history_from_cache()
    ids = E.sleeper_to_gsis()
    by_sw = defaultdict(list)
    for r in rows:
        by_sw[(r["season"], r["week"])].append(r)
    t = time.time()
    for _, rs in sorted(by_sw.items()):
        OM.add_fields(rs, hist, lambda r: r.get("gsis") or ids.get(r.get("sleeper_id") or ""))
    log(f"rows rebuilt from raw data ({time.time() - t:.0f}s)")
    return rows


def full():
    import blitz as BZ
    import own_model_exp2 as X2
    E.augmented_rows = rebuilt_rows
    lab = X2.Lab()
    a = lab.R.base
    ctl = lab.tab(a, a.copy())
    ok = all(not (ctl[p]["pooled"].get("pct") or 0) and not (ctl[p]["pooled"].get("z") or 0) for p in X.SKILL)
    print(f"control 0 +- 0: {ok}", flush=True)
    out = {"control_zero": ok, "variants": {}}
    for name, kw in (("V1_position_blitz", {}), ("V1_lag2", {"lag": 2})):
        ov = X.blitz_columns(lab.R, **kw)
        pred = lab.walk(X.add(BZ.FEATURES), override=ov)
        mask = np.abs(ov["om_blitz_dev"]) >= BZ.TARGETED
        res = lab.judge(name, pred, sound=X.BLITZ_SOUND, extra_mask=mask)
        tab = lab.tab(a, pred)
        for p in X.SKILL:   # protocol.verdict as well, for the small-win path by name
            v = P.verdict(tab[p]["seasons"], subset=res["positions"][p]["subset"], sound=X.BLITZ_SOUND)
            res["positions"][p]["verdict"] = {k: v[k] for k in ("adopt", "path", "two_se", "small_win", "reasons")}
        out["variants"][name] = res
    (ROOT / "reports" / "research_blitz_share_phase2_full.json").write_text(json.dumps(E._clean(out), indent=1, default=str))
    print("wrote reports/research_blitz_share_phase2_full.json")


if __name__ == "__main__":
    full() if "--full" in sys.argv else main()
