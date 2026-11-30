"""Paired check (offline; numpy): the RB prospect model with the dynasty rank against the carryover,
held out by target season 2023-25, on the error in expected points above replacement (SE over players).
Research Dec 2026 (reports/research_prospects_2026_12.md).

    python scripts/prospect_rb_check.py
"""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import keepers as K  # noqa: E402
import keepers_fit as KF  # noqa: E402
from own_model import load_draft  # noqa: E402


def main(extras=(("none", []), ("dyn", ["dyn_l", "dyn_na"]))):
    scoring, players = KF.SF.sim_scoring(), KF.SF.sleeper_players()
    ids = {}
    with (KF.CACHE / "db_playerids.csv").open(newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("sleeper_id") not in (None, "", "NA"):
                ids[r["sleeper_id"]] = r.get("gsis_id")
    dg = load_draft(KF.CACHE / "db_playerids.csv")
    draft = {sid: dg[g] for sid, g in ids.items() if g in dg}
    last = {s: (17 if s < 2021 else 18) for s in KF.SEASONS}
    last[2026] = 11
    tables = KF.young_tables(KF.SEASONS, scoring, players, last)
    import own_model_eval as E
    hist = E.history_from_cache()
    prows = KF.prospect_rows(tables, players, draft, KF.team_ppg(KF.CACHE / "games.csv"),
                             lambda pid, s: K.opportunity_share(hist, ids.get(pid), s), KF.prospect_extra_inputs(hist, ids))
    full = {s: KF.season_table(s, last[s], scoring, players) for s in KF.SEASONS}
    crows = KF.pairs(full, players)
    repl = K.load_params().get("replacement") or {}
    out = {}
    keep = dict(K.PROSPECT_EXTRA)
    try:
        for name, ex in extras:
            K.PROSPECT_EXTRA["RB"] = ex
            d, by = [], {}
            for t in (2023, 2024, 2025):
                pm, cm = KF.fit_prospect(prows, t), KF.fit_carryover(crows, t)
                for r in prows:
                    if r["target"] != t or r["pos"] != "RB":
                        continue
                    p, psd = K.prospect_project("RB", r, {"prospect": pm})
                    c, csd = K.project("RB", r["ppg"], r["games"], r["age"], {"carryover": cm})
                    rp = repl.get("RB", 0.0)
                    y = max(r["y"] - rp, 0.0)
                    x = abs(K.expected_par(c - rp, csd) - y) - abs(K.expected_par(p - rp, psd) - y)
                    d.append(x)
                    by.setdefault(t, []).append(x)
            a = np.array(d)
            se = a.std(ddof=1) / math.sqrt(len(a))
            out[name] = {"n": len(a), "gain_vs_carryover": round(float(a.mean()), 3), "z": round(float(a.mean() / se), 2),
                         "by_target": {t: round(float(np.mean(v)), 3) for t, v in by.items()}}
            print(name, out[name])
    finally:
        K.PROSPECT_EXTRA.clear()
        K.PROSPECT_EXTRA.update(keep)
    return out


if __name__ == "__main__":
    res = main()
    p = KF.ROOT / "reports" / "research_prospects_2026_12.json"
    if p.exists():
        d = json.loads(p.read_text())
        d["rb_vs_carryover"] = res
        p.write_text(json.dumps(d, indent=1, default=float))
