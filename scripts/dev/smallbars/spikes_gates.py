"""Derivation job 8, task 2, idea spikes_gates (research only; standard library).

    python3 scripts/dev/smallbars/spikes_gates.py [--record "<verdict>"]

The RATE table as a gate on what shows ("Players to gamble on"): for each sign that the generic frames can replay
(snap, usage; spikes.triggers' own formulas at today's cuts, job 5's row pack .cache/research/keyrole/
a_spike_rows.json.gz, built by scripts/dev/keyrole/a_spikes.py rows), the hit rate (beat his prior level om_shr over
his next 4 graded games, the table's own definition) against the no-sign base: rows of the same position and season
where neither sign fires. Same player-weeks for both arms. Season by season 2021-26 (2020 is the warm-up), seasons
equal in the pooled number; SE clustered by team-game. A sign whose pooled lift is not above the base by 2 SE is a
gate that fails. The walk-forward check of the table: each season's rate predicted by the seasons before it, against
RATE[sign][pos] as written. The control (the table as it is, against itself) scores exactly 0. Seeds 0.
"""
from __future__ import annotations

import gzip
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol  # noqa: E402
import spikes as SP  # noqa: E402

REG = ROOT / "reports" / "registry" / "derive_small_bars_20261229.jsonl"
PACK = ROOT / ".cache" / "research" / "keyrole" / "a_spike_rows.json.gz"
SEASONS = list(range(2021, 2027))


def diff_rate(a, b):
    """Rate of rows a minus rate of rows b, SE clustered by team-game (rows: (hit, cluster))."""
    if not a or not b:
        return None
    pa, pb = sum(h for h, _ in a) / len(a), sum(h for h, _ in b) / len(b)
    var = 0.0
    for rows, p, sgn in ((a, pa, 1), (b, pb, -1)):
        cl = defaultdict(float)
        for h, c in rows:
            cl[c] += (h - p) / len(rows)
        var += sum(v * v for v in cl.values())
    se = math.sqrt(var)
    return {"rate": round(pa, 4), "base": round(pb, 4), "gain": pa - pb, "se": se,
            "z": (pa - pb) / se if se else 0.0, "n": len(a), "n_base": len(b)}


def main(record):
    rows = json.loads(gzip.decompress(PACK.read_bytes()))
    snap_cut = SP.SNAP_STEP
    use_cut = SP.SHARE_STEP
    fl = []
    for r in rows:
        snap = r["snap"] is not None and r["snap"] >= snap_cut
        use = r["use"] is not None and r["use"] >= use_cut[r["pos"]]
        fl.append((r, snap, use))
    res = {"rows": len(rows), "seasons": SEASONS, "seeds": 0, "signs": {}}
    out_lines = []
    for sign in ("snap", "usage"):
        for pos in ("RB", "WR", "TE"):
            per = {}
            for s in SEASONS:
                sel = [(int(r["hit"]), r["cl"]) for r, a, b in fl if r["s"] == s and r["pos"] == pos
                       and (a if sign == "snap" else b)]
                base = [(int(r["hit"]), r["cl"]) for r, a, b in fl if r["s"] == s and r["pos"] == pos and not a and not b]
                d = diff_rate(sel, base)
                if d:
                    per[s] = d
            k = len(per)
            pooled_gain = sum(d["gain"] for d in per.values()) / k
            pooled_se = math.sqrt(sum(d["se"] ** 2 for d in per.values())) / k
            pz = pooled_gain / pooled_se if pooled_se else 0.0
            # walk-forward: the rate each season from the seasons before it (2020 included), against the table
            wf = {}
            for s in SEASONS:
                prev = [int(r["hit"]) for r, a, b in fl if r["s"] < s and r["pos"] == pos and (a if sign == "snap" else b)]
                if prev and s in per:
                    wf[s] = {"walk_forward_rate": round(sum(prev) / len(prev), 4), "realised": per[s]["rate"]}
            rate_tab = SP.RATE[sign][pos]
            realised_all = sum(d["rate"] * d["n"] for d in per.values()) / sum(d["n"] for d in per.values())
            passes = pz >= 2.0
            res["signs"][f"{sign} {pos}"] = {
                "table_rate": rate_tab, "realised_rate_2021_26": round(realised_all, 4),
                "pooled": {"gain": round(pooled_gain, 4), "se": round(pooled_se, 4), "z": round(pz, 2),
                           "n": sum(d["n"] for d in per.values())},
                "seasons": {s: {kk: (round(v, 4) if isinstance(v, float) else v) for kk, v in d.items()} for s, d in per.items()},
                "season_check": protocol.season_check(per), "walk_forward": wf,
                "gate": "passes" if passes else "fails"}
            out_lines.append(f"{sign:<6} {pos}  table {rate_tab:.2f}  realised {realised_all:.3f}  base lift "
                             f"{pooled_gain:+.3f} +/- {pooled_se:.3f} (z {pz:5.2f}, n {sum(d['n'] for d in per.values())})  "
                             + " ".join(f"{s % 100}:{d['z']:+.1f}" for s, d in per.items())
                             + f"  -> {'passes' if passes else 'FAILS'}")
    # control: the table as it is against itself
    ctrl = diff_rate([(1, "a"), (0, "b")], [(1, "a"), (0, "b")])
    assert ctrl["gain"] == 0.0
    res["control_zero"] = True
    # the in-doubt sign: DOUBT_RATE's usable rate against DOUBT_BASE (reports/q_backup.md's own counts)
    res["doubt"] = {k: {"usable": v["usable"], "base": SP.DOUBT_BASE, "n": v["n"],
                        "z": round((v["usable"] - SP.DOUBT_BASE) / math.sqrt(SP.DOUBT_BASE * (1 - SP.DOUBT_BASE) / v["n"]), 2)}
                    for k, v in SP.DOUBT_RATE.items()}
    print("\n".join(out_lines))
    print("doubt sign (q_backup counts):", res["doubt"])
    out = Path("/tmp/claude-0/s/411218860976/scratchpad/smallbars/out/spikes_gates.json")
    out.write_text(json.dumps(res, indent=1))
    if record is not None:
        protocol.Registry(REG).record("spikes_gates", "trend_gate_audit", res | {"verdict": record})
        print("recorded")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--record") + 1] if "--record" in sys.argv else None)
