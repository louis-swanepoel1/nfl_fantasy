"""Matrix rows 2020..2025 and 2026 W2..UNTIL from the code dir's cached raw files (matrix.py build, the week capped)."""
import os, sys, time
sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))
import json, matrix as M
league_file, until = sys.argv[1], int(sys.argv[2])
M.use_numpy()
from pathlib import Path
cfg = json.loads(Path("config.json").read_text())
f = M.Fetcher()
league = json.loads(Path(league_file).read_text())
U = M.Universe(f, int(league["season"]), league)
for s in range(2020, U.current + 1):
    last = 18 if s < U.current else until
    for w in range(2, last + 1):
        t = time.time()
        rows = M.cached_rows(U, s, w)
        print(f"{s} W{w}: {len(rows)} rows ({time.time() - t:.0f}s)", flush=True)
