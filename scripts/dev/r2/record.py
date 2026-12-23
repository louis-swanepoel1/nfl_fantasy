"""Round 2 redo: write every variant's result to the registry (after the scores).

    python3 scripts/dev/r2/record.py <scratchpad>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import protocol  # noqa: E402

KEYS = ("n", "today", "plateau_centre", "plateau", "open_lo", "open_hi", "pooled_opt", "ci68", "ci95", "nested_picks",
        "nested", "proposed", "pooled", "latest", "targeted", "sound", "same_as_today")


def slim(r):
    return {k: r[k] for k in KEYS if k in r} if isinstance(r, dict) and "plateau_centre" in r else r


def walk(x):
    if isinstance(x, dict):
        if "plateau_centre" in x:
            extra = {k: walk(v) for k, v in x.items() if k not in KEYS and k not in ("curve", "table", "bins")}
            return {**slim(x), **extra}
        return {k: walk(v) for k, v in x.items() if k not in ("curve", "table")}
    return x


def main(pad: Path):
    r = protocol.Registry(ROOT / "reports" / "registry" / "redo_r2_bars_rungs.jsonl")
    kd = json.loads((pad / "r2" / "kdef.json").read_text())
    pr = json.loads((pad / "r2" / "pairs.json").read_text())
    bd = json.loads((pad / "r2" / "bids.json").read_text())
    r.record("r2_stream", "stream_bar", walk({"cost_cells": kd["cost_cells"], **kd["stream"]}))
    r.record("r2_pivot", "switch_bar_replay", walk(kd["pivot"]))
    r.record("r2_fa_edge", "free_vs_claim", walk(kd["fa_edge"]))
    r.record("r2_keep", "kdef_keep", walk(pr["keep"]))
    r.record("r2_close", "close_ratio", walk(pr["close"]))
    r.record("r2_rungs", "ladder", walk({k: v for k, v in bd.items() if k != "go_for_it"}))
    r.record("r2_gfi", "price_to_win", walk(bd["go_for_it"]))
    out = ROOT / "reports" / "registry" / "redo_r2_bars_rungs.json"
    out.write_text(json.dumps({"kdef": walk(kd), "pairs": walk(pr), "bids": walk(bd),
                               "curves": {"stream_pooled": kd["stream"]["pooled"]["curve"],
                                          "pivot_K": kd["pivot"]["K"]["p_main"]["curve"], "pivot_DEF": kd["pivot"]["DEF"]["p_main"]["curve"],
                                          "keep_pooled": pr["keep"]["pooled"]["curve"],
                                          "ladder_q": bd["LADDER_Q"]["curve"], "ladder_q_table": bd["LADDER_Q"]["table"],
                                          "min_start_gain": bd["MIN_START_GAIN"]["curve"]}}, indent=1, default=float))
    print("recorded", out, out.stat().st_size)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
