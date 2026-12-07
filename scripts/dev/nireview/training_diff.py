"""Reviewer scratch: data/training rows on this branch vs origin/main: which fields differ, and is
p_play_roles == main's p_play on every row."""
import gzip, json, subprocess, sys
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
for s in range(2021, 2026):
    p = f"data/training/rows_{s}.json.gz"
    old = json.loads(gzip.decompress(subprocess.run(["git", "-C", str(ROOT), "show", f"origin/main:{p}"], capture_output=True, check=True).stdout))
    new = json.loads(gzip.decompress((ROOT / p).read_bytes()))
    if isinstance(old, dict):
        old, new = old.get("rows", old), new.get("rows", new)
    diff, bad, chg = defaultdict(int), 0, 0
    assert len(old) == len(new), (len(old), len(new))
    for a, b in zip(old, new):
        for k in set(a) | set(b):
            if k == "p_play_roles":
                continue
            if a.get(k) != b.get(k):
                diff[k] += 1
        if b.get("p_play_roles", b.get("p_play")) != a.get("p_play"):
            bad += 1
        chg += a.get("p_play") != b.get("p_play")
    has = sum("p_play_roles" in b for b in new)
    print(s, "with p_play_roles", has, "rows", len(old), "fields differing", dict(diff), "p_play_roles != main p_play:", bad)
