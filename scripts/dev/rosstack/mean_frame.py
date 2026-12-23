"""The frame's members on the MEAN scale (the board's sums run on the mean; the frame serves the median).

research_later_weeks.build() is re-run unchanged; its predict_rows is wrapped so that every call also returns the
same model's prediction before the median offsets (own_model's mean fit), kept beside the served value.
Writes .cache/research_ros_stack_mean.json.gz ({"<i0>": [L_mean, N_mean or null, neutral_mean, L_served]}); the
frame file itself is not written. Offline, numpy; about 2 minutes.
"""
import gzip
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import research_later_weeks as RL  # noqa: E402
from sources import CACHE  # noqa: E402

OUT = CACHE / "research_ros_stack_mean.json.gz"
if __name__ == "__main__":
    calls = {}
    orig = RL.predict_rows

    def both(D, m, X, rows_i, pos):
        served = orig(D, m, X, rows_i, pos)
        mean = orig(D, {**m, "offsets": None}, X, rows_i, pos)
        calls[int(rows_i[0])] = (served.tolist(), mean.tolist())
        return served
    RL.predict_rows = both
    rs = RL.build()
    old = {(r["i0"], r["h"]): r for r in json.loads(gzip.decompress(RL.ROWS_CACHE.read_bytes()))}
    out, bad = {}, 0
    for r in rs:
        o = old.get((r["i0"], r["h"]))
        if o is None or abs(o["L"] - r["L"]) > 1e-9 or abs(o["neutral"] - r["neutral"]) > 1e-9:
            bad += 1
        if str(r["i0"]) in out:
            continue
        served, mean = calls[r["i0"]]
        assert abs(served[0] - r["L"]) < 1e-9 and abs(served[-1] - r["neutral"]) < 1e-9
        n_mean = None
        if r["N"] is not None:
            assert abs(served[1] - r["N"]) < 1e-9
            n_mean = mean[1]
        out[str(r["i0"])] = [mean[0], n_mean, mean[-1], r["L"]]
    OUT.write_bytes(gzip.compress(json.dumps(out).encode()))
    print(len(rs), "rows,", len(old), "cached;", len(out), "origins;", bad, "rows differ from the cached frame")
