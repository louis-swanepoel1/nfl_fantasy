"""nflverse Next Gen Stats, weekly, as point-in-time player features (stdlib only).

Source (free): nflverse-data release `nextgen_stats`, files ngs_receiving.csv.gz, ngs_rushing.csv.gz
(and ngs_passing.csv.gz), 2016 to the current week. Week 0 is a season total and is skipped. Only
players with enough targets / carries that week appear, so a rolling mean is weighted by volume and
shrunk toward the position's mean.

Features for a row (player, season, week) use only weeks before it: his last 16 listed games
(last season's at half weight), each weighted by its targets (receiving) or carries (rushing), with
K volume-units of the position mean as the prior:
  receiving (WR/TE; RB too): ngs_sep (avg separation, yards), ngs_cush (avg cushion),
      ngs_iay (avg intended air yards), ngs_ays (share of the team's intended air yards, %),
      ngs_yacoe (YAC above expectation per catch), ngs_n (targets behind them)
  rushing (RB): ngs_ryoe (rush yards over expected per attempt), ngs_eff (efficiency: distance
      travelled per rush yard), ngs_box8 (% of carries against 8+ in the box), ngs_rn

    python scripts/ngs.py pack <dir with ngs_*.csv.gz>   # writes .cache/ngs_weekly.json.gz
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import sys
from bisect import bisect_left
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"
PACKED = CACHE / "ngs_weekly.json.gz"
URL = "https://github.com/nflverse/nflverse-data/releases/download/nextgen_stats/ngs_{kind}.csv.gz"

REC = {"avg_separation": "sep", "avg_cushion": "cush", "avg_intended_air_yards": "iay",
       "percent_share_of_intended_air_yards": "ays", "avg_yac_above_expectation": "yacoe"}
RUSH = {"rush_yards_over_expected_per_att": "ryoe", "efficiency": "eff",
        "percent_attempts_gte_eight_defenders": "box8"}
K_REC = 20.0        # targets of the position mean in the prior
K_RUSH = 40.0       # carries
PREV_W = 0.5
N_GAMES = 16
FIELDS = tuple(f"ngs_{v}" for v in REC.values()) + ("ngs_n",) + tuple(f"ngs_{v}" for v in RUSH.values()) + ("ngs_rn",)


def _f(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def pack_rows(rec_rows, rush_rows, first_season: int = 2019) -> dict:
    """{"rec": {gsis: [[season, week, targets, sep, cush, iay, ays, yacoe], ...]}, "rush": {...}}"""
    out = {"rec": {}, "rush": {}}
    for kind, rows, cols, vol in (("rec", rec_rows, REC, "targets"), ("rush", rush_rows, RUSH, "rush_attempts")):
        for r in rows:
            if r.get("season_type") != "REG" or r.get("week") in ("0", "", None) or not r.get("player_gsis_id"):
                continue
            s, w = int(r["season"]), int(r["week"])
            if s < first_season:
                continue
            n = _f(r.get(vol)) or 0.0
            if n <= 0:
                continue
            out[kind].setdefault(r["player_gsis_id"], []).append([s, w, n] + [_f(r.get(c)) for c in cols])
    for kind in out:
        for g in out[kind]:
            out[kind][g].sort()
    return out


def pack(src_dir: Path, dest: Path = PACKED) -> dict:
    def read(k):
        with gzip.open(Path(src_dir) / f"ngs_{k}.csv.gz", "rt", newline="") as fh:
            return list(csv.DictReader(fh))
    packed = pack_rows(read("receiving"), read("rushing"))
    dest.write_bytes(gzip.compress(json.dumps(packed, separators=(",", ":")).encode(), 9))
    return packed


def load(path: Path = PACKED) -> dict | None:
    return json.loads(gzip.decompress(Path(path).read_bytes())) if Path(path).exists() else None


class NGS:
    def __init__(self, packed: dict):
        self.d = packed
        self.keys = {k: {g: [(e[0], e[1]) for e in v] for g, v in packed[k].items()} for k in ("rec", "rush")}
        # Position-free league means (volume-weighted) per season: the prior.
        self.mean = {}
        for kind, cols in (("rec", REC), ("rush", RUSH)):
            acc = {}
            for v in packed[kind].values():
                for e in v:
                    a = acc.setdefault(e[0], [[0.0, 0.0] for _ in cols])
                    for j in range(len(cols)):
                        if e[3 + j] is not None:
                            a[j][0] += e[2] * e[3 + j]
                            a[j][1] += e[2]
            self.mean[kind] = {s: [x / n if n else 0.0 for x, n in a] for s, a in acc.items()}

    def _prior(self, kind: str, season: int) -> list[float]:
        m = self.mean[kind]
        if not m:
            return [0.0] * len(REC if kind == "rec" else RUSH)
        s = max((y for y in m if y < season), default=None)   # last finished season: point-in-time
        return m[s] if s is not None else m[min(m)]

    def _roll(self, kind: str, cols: dict, gsis: str, season: int, week: int, k: float) -> tuple[list, float]:
        v = self.d[kind].get(gsis) or []
        i = bisect_left(self.keys[kind].get(gsis) or [], (season, week))
        past = [e for e in v[:i] if e[0] >= season - 1][-N_GAMES:]
        prior = self._prior(kind, season)
        num = [k * p for p in prior]
        den = [k] * len(cols)
        tot = 0.0
        for e in past:
            wt = e[2] * (1.0 if e[0] == season else PREV_W)
            tot += wt
            for j in range(len(cols)):
                if e[3 + j] is not None:
                    num[j] += wt * e[3 + j]
                    den[j] += wt
        return [a / b for a, b in zip(num, den)], tot

    def features(self, gsis: str | None, season: int, week: int) -> dict:
        out = {}
        for kind, cols, k, nkey in (("rec", REC, K_REC, "ngs_n"), ("rush", RUSH, K_RUSH, "ngs_rn")):
            vals, tot = self._roll(kind, cols, gsis or "", season, week, k)
            for name, x in zip(cols.values(), vals):
                out[f"ngs_{name}"] = x
            out[nkey] = math.log1p(tot)
        return out


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "pack":
        p = pack(Path(sys.argv[2]))
        print({k: len(v) for k, v in p.items()}, f"wrote {PACKED} ({PACKED.stat().st_size / 1e6:.1f} MB)")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
