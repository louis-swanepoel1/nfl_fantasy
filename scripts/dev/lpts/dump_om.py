"""Dump the Base model's om_* fields rebuilt on league points (base_exp.refields, mode "league") and om_ret, keyed by
(season, week, gsis), for the Blend refit that swaps the matrix's om_* columns (refit.py LO_*). Offline; numpy.

    python scripts/dev/lpts/dump_om.py      # writes .cache/lpts/om_league.npz
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import base_exp as B  # noqa: E402


class _R:
    def __init__(self):
        self.rows = B.E.augmented_rows()


def main():
    R = _R()
    ids = B.E.sleeper_to_gsis()
    keys = [f"{r['season']}|{r['week']}|{r.get('gsis') or ids.get(r.get('sleeper_id') or '') or ''}" for r in R.rows]
    out = {"keys": np.array(keys)}
    for mode in ("ppr", "league"):
        cols = B.refields(R, mode)
        for k, v in cols.items():
            out[f"{mode}__{k}"] = v
    np.savez_compressed(B.OUT.parent / "om_league.npz", **out)


if __name__ == "__main__":
    main()
