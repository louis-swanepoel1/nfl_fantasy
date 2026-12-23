"""Play-chance recalibration, step 4: the sim_proj.json leak. Research only (standard library); reads the shared
.cache (never the network), writes only to the out folder.

.cache/sim_proj.json = matrix.Models.predict walk-forward (sim_fit.board_projections). The matrix reads the row's
`sleeper`, Sleeper's projection as stored AFTER the game: 0 or near it for a man who sat. So a row that sat carries
a projection near 0. sim.fit buckets rows by that projection, and a bucket's `dnp` (the chance a player with no
listing sits, the cap in sim.play_prob) is the share of its p >= 0.99 rows that sat: the sitters pile into the
lowest bucket and every other bucket reads about 0.

De-leaked here: a row that sat gets a + b x `recent` (his points a game before the week), a and b fitted per
position on the rows that played (proj on recent); rows that played keep their projection.

    python scripts/dev/pcalib/leak.py <.cache> <out folder> [--record]
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import sim  # noqa: E402
import sim_fit as SF  # noqa: E402


def main():
    cache, outp = Path(sys.argv[1]), Path(sys.argv[2])
    SF.CACHE = cache
    raw = SF.load_rows()
    proj = json.loads((cache / "sim_proj.json").read_text())
    rows = SF.attach(raw, proj)
    rawk = {SF.row_key(r): r for r in raw}
    for r in rows:
        x = rawk[f"{r['season']}|{r['week']}|{r['pos']}|{r['team']}|{r['sleeper_id']}"]
        r["recent"], r["sl"], r["status"] = x.get("recent"), x.get("sleeper"), x.get("status")
    res = {}
    # 1. the leak
    tab = {}
    for name, f in (("Questionable RB", lambda r: r["pos"] == "RB" and r["status"] == "Questionable"),
                    ("Questionable WR", lambda r: r["pos"] == "WR" and r["status"] == "Questionable"),
                    ("no listing (p >= 0.99) RB/WR/TE, 8+ a game before", lambda r: r["pos"] in ("RB", "WR", "TE") and r["p_play"] >= 0.99 and (r["recent"] or 0) >= 8),
                    ("no listing (p >= 0.99) QB, 12+ a game before", lambda r: r["pos"] == "QB" and r["p_play"] >= 0.99 and (r["recent"] or 0) >= 12)):
        for pl in (True, False):
            rs = [r for r in rows if f(r) and r["played"] == pl and r["recent"] is not None]
            if rs:
                tab[f"{name} | {'played' if pl else 'sat'}"] = {
                    "n": len(rs), "proj": round(sum(r["proj"] for r in rs) / len(rs), 2),
                    "sleeper_stored": round(sum((r["sl"] or 0) for r in rs) / len(rs), 2),
                    "recent": round(sum(r["recent"] for r in rs) / len(rs), 2),
                    "sleeper_zero_or_none": round(sum(1 for r in rs if not r["sl"]) / len(rs), 3)}
    res["leak"] = tab
    for k, v in tab.items():
        print(k, v)
    # 2. de-leak
    fixed = []
    coef = {}
    for pos in sim.POSITIONS:
        pr = [(r["recent"], r["proj"]) for r in rows if r["pos"] == pos and r["played"] and r["recent"] is not None]
        if len(pr) < 50:
            continue
        mx = sum(x for x, _ in pr) / len(pr)
        my = sum(y for _, y in pr) / len(pr)
        b = sum((x - mx) * (y - my) for x, y in pr) / max(1e-9, sum((x - mx) ** 2 for x, _ in pr))
        coef[pos] = (my - b * mx, b)
    res["proj_on_recent"] = {k: [round(a, 3), round(b, 3)] for k, (a, b) in coef.items()}
    print("proj ~ a + b recent (played rows)", res["proj_on_recent"])
    for r in rows:
        r2 = dict(r)
        if not r["played"] and r["recent"] is not None and r["pos"] in coef:
            a, b = coef[r["pos"]]
            r2["proj"] = round(max(0.0, a + b * r["recent"]), 3)
        fixed.append(r2)
    # 2b. the amendment (frame.py reserve_fix): a row whose weekly roster status is not ACT or INA is ruled out
    import csv
    st = {}
    for y in range(2020, 2027):
        f = cache / f"roster_weekly_{y}.csv"
        if f.exists():
            with f.open() as fh:
                for x in csv.DictReader(fh):
                    if x.get("sleeper_id") and x.get("game_type") == "REG":
                        st[(y, int(x["week"]), x["sleeper_id"])] = x["status"]
    fixed2 = [dict(r, p_play=0.0) if st.get((r["season"], r["week"], str(r["sleeper_id"])), "ACT") not in ("ACT", "INA") else r
              for r in fixed]
    res["reserve_rows_ruled_out"] = sum(1 for a, b in zip(fixed, fixed2) if a["p_play"] != b["p_play"])
    print("reserve rows ruled out", res["reserve_rows_ruled_out"])
    # 3. the live marginals' dnp, as sim_fit.py params fits them (through the live file's week)
    live = json.loads((ROOT / "data" / "sim_params.json").read_text())
    rng = json.loads((ROOT / "data" / "range_params.json").read_text())
    s, w = live["season"], live["week"]
    pl, pf, pf2 = sim.fit(rows, s, w), sim.fit(fixed, s, w), sim.fit(fixed2, s, w)
    res["dnp_buckets"] = {}
    for pos in sim.POSITIONS:
        if pos == "DEF":
            continue
        row = {"live_file": [(b["lo"], b["dnp"]) for b in live["marginals"][pos]["buckets"]],
               "refit_leaked": [(b["lo"], b["dnp"]) for b in pl["marginals"][pos]["buckets"]],
               "refit_deleaked": [(b["lo"], b["dnp"]) for b in pf["marginals"][pos]["buckets"]],
               "refit_deleaked_reserve_out": [(b["lo"], b["dnp"]) for b in pf2["marginals"][pos]["buckets"]],
               "range_params_own_mean": [(b["lo"], b["dnp"]) for b in rng["marginals"][pos]["buckets"]]}
        res["dnp_buckets"][pos] = row
        print(pos)
        for k, v in row.items():
            print(f"   {k:28s}", "  ".join(f"{lo:g}+:{100 * d:.1f}%" for lo, d in v))
    qsame = all(a["q"] == b["q"] for pos in pl["marginals"] for a, b in zip(pl["marginals"][pos]["buckets"], pf["marginals"][pos]["buckets"]))
    res["healthy_quantiles_identical"] = qsame
    print("healthy quantiles identical leaked vs de-leaked:", qsame)
    # 4. lineup_dnp_factor, as sim_fit.tune reads it (2025 lineups): starters who sat / expected, no simulation needed
    out = {}
    for name, rr in (("leaked", rows), ("deleaked", fixed), ("deleaked_reserve_out", fixed2)):
        real, exp, exp_cap, n = 0, 0.0, 0.0, 0
        for wk in SF.SELECT_WEEKS:
            f = cache / f"sim_matchups_{SF.SELECT_SEASON}_{wk}.json"
            if not f.exists():
                continue
            params = sim.fit(rr, SF.SELECT_SEASON, wk)
            by_id = {r["sleeper_id"]: r for r in rr if r["season"] == SF.SELECT_SEASON and r["week"] == wk}
            for m in json.loads(f.read_text()):
                for pid in m.get("starters") or []:
                    r = by_id.get(pid)
                    if r:
                        mg = sim._marginal(r["pos"], params)
                        e = 1 - sim.play_prob(r["p_play"], mg.dnp(r["proj"]))
                        exp += e
                        exp_cap += (1 - r["p_play"])
                        real += not r["played"]
                        n += 1
        out[name] = {"starters": n, "sat": real, "expected": round(exp, 1), "expected_report_only": round(exp_cap, 1),
                     "lineup_dnp_factor": round(real / exp, 3) if exp else None}
        print("lineup_dnp_factor", name, out[name])
    out["live_file"] = live.get("lineup_dnp_factor")
    res["lineup_dnp_factor"] = out
    # 5. what the cap serves a healthy starter live: chance to sit at his projection
    res["cap_examples"] = {}
    for pos, v in (("RB", 15.0), ("WR", 14.0), ("TE", 10.0), ("QB", 18.0)):
        res["cap_examples"][f"{pos} {v}"] = {k: round(sim._marginal(pos, p).dnp(v), 4) for k, p in (("live_file", live), ("refit_leaked", pl), ("refit_deleaked", pf), ("refit_deleaked_reserve_out", pf2))}
    print("chance a no-listing player sits at that projection:", res["cap_examples"])
    (outp / "leak.json").write_text(json.dumps(res, indent=1))
    if "--record" in sys.argv:
        import protocol
        protocol.Registry(ROOT / "reports" / "registry" / "play_chance_calib.jsonl").record("sim_proj_leak", "measure", res)
        print("recorded")


if __name__ == "__main__":
    main()
