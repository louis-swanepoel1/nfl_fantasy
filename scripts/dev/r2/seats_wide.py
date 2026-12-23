"""Round 2 redo: Stage 10's seats with a wide market-quantile grid (0.05 to 0.99), so the rungs can be
derived past both edges of Stage 10's grid (0.5 to 0.95).

    python3 scripts/dev/r2/seats_wide.py --cache <shared .cache> --out <scratch>/seats.json
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stage10"))
import build  # noqa: E402

build.QS = tuple(round(0.05 * i, 2) for i in range(1, 20)) + (0.975, 0.99)

if __name__ == "__main__":
    build.main()
