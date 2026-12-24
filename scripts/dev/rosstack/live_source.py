"""The season average as a live build holds it, for every frame origin: own_model's om_ppg / om_g on the origin row.
Writes .cache/research_ros_stack_ppg.json.gz ({"<s>|<w0>|<gsis>": [om_ppg, om_g]}). Offline, numpy."""
import gzip
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import calibrate as C  # noqa: E402
import own_model_eval as E  # noqa: E402
from sources import CACHE  # noqa: E402

OUT = CACHE / "research_ros_stack_ppg.json.gz"
if __name__ == "__main__":
    rs = json.loads(gzip.decompress((CACHE / "research_later_weeks_rows.json.gz").read_bytes()))
    D = C.Data(E.augmented_rows(print), C.opponents())
    out, bad = {}, 0
    for r in rs:
        k = f"{r['s']}|{r['w0']}|{r['key']}"
        if k in out:
            continue
        row = D.rows[r["i0"]]
        if (row["season"], row["week"], row["pos"]) != (r["s"], r["w0"], r["pos"]):
            bad += 1
            continue
        out[k] = [row.get("om_ppg"), row.get("om_g")]
    OUT.write_bytes(gzip.compress(json.dumps(out).encode()))
    print(len(out), "origins,", bad, "index mismatches")
